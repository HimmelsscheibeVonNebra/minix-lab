#!/usr/bin/env python3
"""build-image.py — 공식 MINIX 3.3.0 ISO 에서 강의용 축소 이미지(images/minix-lab.iso.zst)를 만든다.

    python3 -I scripts/build-image.py --iso 공식.iso --mkfs <mkfs.mfs> --out images/minix-lab.iso.zst
        [--course course] [--work DIR]

하는 일
  1. ISO 의 MFS 파티션 두 개(루트, /usr)를 아래 정책대로 호스트 트리로 꺼낸다.
     장치 노드·심볼릭 링크·소유자·모드는 메타데이터로 따로 적어 둔다.
  2. 트리를 고친다: /etc/ttys 의 tty00 을 getty 대신 scripts/image-overlay/etc/serial-shell 로(자동 로그인 셸),
     motd 표식, course/ → /home/student.
  3. mkfs.mfs(minix/usr.sbin/mkfs.mfs 를 리눅스로 빌드, scripts/build-mkfs.sh)로 MFS V3 이미지 두 개를 만든다.
  4. ISO 앞 6 MiB(MBR·El Torito·ISO9660)는 그대로 두고 파티션 표와 BOOT.CFG(timeout)만 고쳐 세 조각을 이어 붙인다.
  5. zstd -19 로 압축하고 .size(압축을 푼 바이트 수)를 적는다(v86 가 키트의 약속).

ISO 와 그 안에서 나온 파일은 신뢰하지 않는 데이터다. 이 스크립트는 그것을 읽어 쓰기만 하고
실행하는 것은 직접 빌드한 mkfs.mfs 와 시스템의 zstd뿐이다.
"""
import argparse
import os
import shutil
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mfs  # noqa: E402  (같은 디렉터리, 직접 만든 MFS 읽기 도구)

SECTOR = 512
ISO_SECTORS = 12288            # 파티션 표의 첫 항목: MBR + El Torito + ISO9660 (+ 채움). 원본 그대로
ISO_BYTES = ISO_SECTORS * SECTOR
BLOCK = 4096                   # 원본 루트·/usr 와 같은 블록·존 크기
BOOTCFG_SECTOR = 73            # 원본 ISO9660 의 /BOOT.CFG (1,852 B)

# ---- 무엇을 남길지 ------------------------------------------------------------
ROOT_DROP = ('/etc/mtree', '/boot/minix', '/boot/minix_default', '/boot/minix_latest')
USR_DROP_TOP = ('tests', 'install', 'man', 'benchmarks', 'games', 'ast', 'mdec', 'pkg', 'Makefile')
USR_SHARE_KEEP = ('terminfo', 'tabset', 'nvi', 'examples', 'locale', 'nls')
# /usr/bin 은 하나에 200~550 KB 하는 정적 바이너리다. 강의에서 쓰는 것과 부팅에 필요한 것만 남긴다.
USR_BIN = set("""
    awk basename clear cmp cut diff dirname du env egrep fgrep grep head hexdump id ipcs ipcrm join
    less logger logname lspci lua luac mkfifo nice nl nohup od paste patch printf readlink renice seq
    sed sort stat su tail tee time top touch tr true tput tty uname uniq uptime vi w wc which who whoami
    xargs yes file ldd find machine version getopt indent m4
    login ps svrctl
    devmand syslogd update cdprobe loadramdisk ramdisk eject isoinfo isodir isoread
""".split())
LIB_EXTRA = ('pwdauth',)

TTY00_LINE = 'tty00\t"/bin/sh /etc/serial-shell"\txterm\ton\tsecure\n'
MOTD = """MINIX 3.3.0 (588a35b) - MINIX Lab image
minix-lab: serial console ready on tty00 (auto-login root, TERM=xterm)
Root is a RAM disk; /usr is read-only. Example files: /home/student
"""


def root_keep(path, typ=None):
    for d in ROOT_DROP:
        if path == d or path.startswith(d + '/'):
            return False
    return True


def usr_keep(path, typ=None):
    parts = path.split('/')[1:]
    if not parts:
        return True
    top = parts[0]
    if top in USR_DROP_TOP:
        return False
    if top == 'bin' and len(parts) == 2:
        return parts[1] in USR_BIN
    if top == 'lib':
        return '.so' in parts[-1] or parts[-1] in LIB_EXTRA
    if top == 'include' and len(parts) >= 2 and parts[1] == 'c++':
        return False
    if top == 'share' and len(parts) >= 2 and parts[1] not in USR_SHARE_KEEP:
        return False
    return True


def extract(fs, dest, keep):
    """MFS → 호스트 트리. 메타데이터 목록 [(path, typ, mode, uid, gid, zones)] 을 트리 순서로 돌려준다."""
    meta = []

    def walk(ino, path):
        typ = mfs.fmt_type(ino.i_mode)
        if path and not keep(path, typ):
            return
        meta.append((path, typ, ino.i_mode, ino.i_uid, ino.i_gid, list(ino.i_zone or [])))
        target = dest + path
        if typ == 'd':
            if path:
                os.mkdir(target, 0o755)
            for name, num in fs.readdir(ino):
                if name not in ('.', '..'):
                    walk(fs.inode(num), path + '/' + name)
        elif typ == '-':
            with open(target, 'wb') as g:
                g.write(fs.read_file(ino))
        elif typ == 'l':
            os.symlink(fs.read_file(ino).decode('latin1'), target)
        # 장치 노드(c/b)·기타는 호스트에 만들지 않는다(메타데이터로만 이미지에 들어간다)

    walk(fs.inode(1), '')
    return meta


def add_host_tree(meta, hostdir, guestpath, hostroot):
    """호스트 디렉터리를 복사해 게스트 경로 아래에 (소유자 0:0, 0644/0755)로 추가한다."""
    for dirpath, dirnames, filenames in os.walk(hostdir):
        rel = os.path.relpath(dirpath, hostdir)
        base = guestpath if rel == '.' else guestpath + '/' + rel
        if base:
            meta.append((base, 'd', 0o040755, 0, 0, []))
            os.makedirs(hostroot + base, exist_ok=True)
        for n in sorted(filenames):
            src = os.path.join(dirpath, n)
            mode = 0o100755 if os.access(src, os.X_OK) else 0o100644
            meta.append((base + '/' + n, '-', mode, 0, 0, []))
            shutil.copy2(src, hostroot + base + '/' + n)


def patch_tree(rootdir):
    ttys = os.path.join(rootdir, 'etc/ttys')
    lines = open(ttys, encoding='ascii').read().splitlines(True)
    out, hit = [], 0
    for l in lines:
        if l.startswith('tty00'):
            l, hit = TTY00_LINE, hit + 1
        out.append(l)
    assert hit == 1, '/etc/ttys 에 tty00 줄이 없다'
    open(ttys, 'w', encoding='ascii').write(''.join(out))
    overlay = os.path.join(HERE, 'image-overlay')
    for dirpath, dirnames, filenames in os.walk(overlay):
        rel = os.path.relpath(dirpath, overlay)
        target = os.path.join(rootdir, rel) if rel != '.' else rootdir
        for n in filenames:
            shutil.copy2(os.path.join(dirpath, n), os.path.join(target, n))
    with open(os.path.join(rootdir, 'etc/motd'), 'w', encoding='utf-8') as g:
        g.write(MOTD)
    with open(os.path.join(rootdir, 'etc/profile'), 'a', encoding='utf-8') as g:
        g.write("\n# MINIX Lab: 페이지와 시험이 알아보는 프롬프트\nexport PS1='minix-lab# '\n")


def mode_str(mode):
    t = {'d': 'd', '-': '-', 'l': 's', 'c': 'c', 'b': 'b'}[mfs.fmt_type(mode)]
    suid = 'u' if mode & 0o4000 else '-'
    sgid = 'g' if mode & 0o2000 else '-'
    p = mode & 0o777
    return '%s%s%s%d%d%d' % (t, suid, sgid, p >> 6, (p >> 3) & 7, p & 7)


def write_proto(meta, hostroot, proto, blocks, inodes):
    tree = {'': {'children': {}}}
    for path, typ, mode, uid, gid, zones in meta:
        if path not in tree:
            tree[path] = {'children': {}}
        tree[path]['e'] = (typ, mode, uid, gid, zones)
        if path:
            tree[path.rsplit('/', 1)[0]]['children'][path] = True
    out = ['minix-lab', '%d %d' % (blocks, inodes), 'd--755 0 0']

    def emit(path):
        for child in sorted(tree[path]['children']):
            typ, mode, uid, gid, zones = tree[child]['e']
            name = child.rsplit('/', 1)[1]
            if typ == 'd':
                out.append('%s %s %d %d' % (name, mode_str(mode), uid, gid))
                emit(child)
                out.append('$')
            elif typ in ('c', 'b'):
                dev = zones[0] if zones else 0
                out.append('%s %s %d %d %d %d' % (name, mode_str(mode), uid, gid, (dev >> 8) & 0xFF, dev & 0xFF))
            elif typ == 'l':
                target = os.readlink(hostroot + child).replace('\n', ' ')
                out.append('%s %s %d %d %s' % (name, mode_str(mode), uid, gid, target))
            elif typ == '-':
                out.append('%s %s %d %d %s' % (name, mode_str(mode), uid, gid, hostroot + child))
            else:
                raise SystemExit('지원하지 않는 종류: %s %s' % (typ, child))
            assert len(out[-1]) < 190, '프로토타입 줄이 너무 길다(--work 를 짧은 경로로): ' + out[-1]
    emit('')
    out.append('$')          # 루트 디렉터리의 eat_dir 도 '$' 로 끝난다
    with open(proto, 'w', encoding='latin-1') as g:
        g.write('\n'.join(out) + '\n')


def run_mkfs(mkfs, meta, hostroot, work, name, extra_pct=0):
    """mkfs.mfs 를 돌려 MFS V3 이미지를 만든다. 크기는 데이터에서 계산하고 모자라면 늘려 다시 한다."""
    data = 0
    sizes = {}
    for path, typ, mode, uid, gid, _ in meta:
        if typ == '-':
            n = os.path.getsize(hostroot + path)
            sizes[path] = n
            # 파일: 올림(크기/존) + 간접 존(한 블록에 존 번호 1024개), 빈 파일은 0
            data += (n + BLOCK - 1) // BLOCK + (n // (1024 * BLOCK) + 1 if n else 0)
    children = {}
    for path, typ, mode, uid, gid, _ in meta:
        if typ == 'd' and path:
            parent = path.rsplit('/', 1)[0]
            children[parent] = children.get(parent, 0) + 1
    for path, n in children.items():
        data += (64 * (n + 2) + BLOCK - 1) // BLOCK
    inodes = ((len(meta) + 16) * 105 // 100 + 63) // 64 * 64
    base = data + inodes // 64 + 8
    blocks = (base * (100 + extra_pct) + 99) // 100 + 64
    img = os.path.join(work, name + '.mfs')
    proto = os.path.join(work, name + '.proto')
    write_proto(meta, hostroot, proto, blocks, inodes)
    subprocess.run([mkfs, '-B', str(BLOCK), img, proto], check=True)
    return img, sizes


def fix_nodes(img, meta):
    """mkfs 프로토타입은 sticky 비트와 16비트 넘는 장치 번호를 적을 수 없다 → 아이노드를 직접 고친다."""
    fs = mfs.Mfs(img, 0, writable=True)
    fixed = 0
    for path, typ, mode, uid, gid, zones in meta:
        if not path or not (mode & 0o1000 or (typ in 'cb' and zones and zones[0] >> 16)):
            continue
        ino = fs.lookup(path)
        fs.f.seek(fs.inode_offset(ino.num))
        fs.f.write(struct.pack('<HHhh', mode, ino.i_nlinks, uid, gid))
        if typ in 'cb' and zones:
            fs.f.seek(fs.inode_offset(ino.num) + 24)
            fs.f.write(struct.pack('<II', zones[0], zones[1] if len(zones) > 1 else 0))
        fixed += 1
    fs.f.close()
    return fixed


def verify(img, meta, sizes):
    """만든 이미지를 다시 읽어 정책 목록과 대조한다."""
    fs = mfs.Mfs(img, 0)
    assert fs.sb.s_magic == mfs.SUPER_MAGIC_V3, hex(fs.sb.s_magic)
    total = 0
    for path, typ, mode, uid, gid, zones in meta:
        if not path:
            continue
        ino = fs.lookup(path)
        assert mfs.fmt_type(ino.i_mode) == typ, (path, typ)
        assert (ino.i_mode & 0o7777) == (mode & 0o7777), (path, oct(ino.i_mode), oct(mode))
        assert (ino.i_uid, ino.i_gid) == (uid, gid), (path, ino.i_uid, ino.i_gid)
        if typ == '-':
            assert ino.i_size == sizes[path], (path, ino.i_size, sizes[path])
            total += ino.i_size
        if typ in 'cb' and zones:
            assert ino.i_zone[0] == zones[0], (path, ino.i_zone[0], zones[0])
    return total


def lba2chs(lba):
    c, rem = divmod(lba, 255 * 63)
    h, s = divmod(rem, 63)
    if c > 1023:
        return bytes([0xFE, 0xFF, 0xFF])
    return bytes([s + 1, ((c >> 8) << 6) | h, c & 0xFF])


def mbr_entries(head):
    out = []
    for i in range(4):
        e = head[446 + 16 * i:462 + 16 * i]
        out.append([e[0], e[4], struct.unpack('<I', e[8:12])[0], struct.unpack('<I', e[12:16])[0]])
    return out


def bootcfg(raw):
    """BOOT.CFG 의 timeout 만 1 초로 바꾼다(길이는 그대로). 부트 메뉴는 원본과 같다."""
    data = raw
    text = raw.decode('ascii')
    lines = [l for l in text.split('\n')]
    out = []
    for l in lines:
        if l.startswith('timeout='):
            l = 'timeout=1'
        if not l.startswith('# This space intentionally left blank'):
            out.append(l)
    text = '\n'.join(out)
    need = len(data) - len(text)
    assert need >= 2, 'BOOT.CFG 자리가 모자라다'
    text += '#' + ' ' * (need - 2) + '\n'
    data = text.encode('ascii')
    assert len(data) == len(raw), 'BOOT.CFG 길이가 바뀌면 안 된다'
    return data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--iso', required=True)
    ap.add_argument('--mkfs', required=True, help='리눅스용 mkfs.mfs (scripts/build-mkfs.sh)')
    ap.add_argument('--out', required=True, help='출력 .iso.zst (.size 도 같은 자리에)')
    ap.add_argument('--course', help='게스트 /home/student 에 넣을 호스트 디렉터리')
    ap.add_argument('--work', required=True, help='중간 물건을 둔 빈 디렉터리(경로가 짧을수록 좋다)')
    a = ap.parse_args()

    if os.path.exists(a.work):
        shutil.rmtree(a.work)
    os.makedirs(a.work)
    iso = open(a.iso, 'rb').read(ISO_BYTES)
    parts = mbr_entries(iso)
    assert parts[0][2] == 0 and parts[0][3] == ISO_SECTORS, parts
    images = []
    for idx, name, keep in ((1, 'root', root_keep), (2, 'usr', usr_keep)):
        off = parts[idx][2] * SECTOR
        fs = mfs.Mfs(a.iso, off)
        hostroot = os.path.join(a.work, name)
        os.makedirs(hostroot)
        meta = extract(fs, hostroot, keep)
        if name == 'root':
            patch_tree(hostroot)
            add_host_tree(meta, os.path.join(HERE, 'image-overlay'), '', hostroot)
            if not any(m[0] == '/home/student' for m in meta):
                meta.append(('/home/student', 'd', 0o040755, 0, 0, []))
            if a.course and os.path.isdir(a.course):
                add_host_tree(meta, a.course, '/home/student', hostroot)
        img, sizes = run_mkfs(a.mkfs, meta, hostroot, a.work, name)
        fixed = fix_nodes(img, meta)
        total = verify(img, meta, sizes)
        images.append(img)
        missing = sorted(set(USR_BIN) - {p.rsplit('/', 1)[1] for p, t, *_ in meta if p.startswith('/bin/')}) if name == 'usr' else []
        print('%-4s 항목 %5d  파일 %4d  데이터 %7.1f MB  이미지 %7.1f MB  고친 아이노드 %d' % (
            name, len(meta) - 1, len(sizes), total / 1e6, os.path.getsize(img) / 1e6, fixed))
        if missing:
            print('     /usr/bin 에 없는 이름:', ' '.join(missing))

    head = bytearray(iso)
    off = ISO_SECTORS
    for idx, img in ((1, images[0]), (2, images[1])):
        nsectors = (os.path.getsize(img) + SECTOR - 1) // SECTOR
        e = 446 + 16 * idx
        head[e:e + 16] = struct.pack('<B3sB3sII', parts[idx][0], lba2chs(off), parts[idx][1], lba2chs(off + nsectors - 1), off, nsectors)
        off += nsectors
    off *= SECTOR
    b = BOOTCFG_SECTOR * 2048
    assert head[b:b + 7] == b'banner=', head[b:b + 20]
    n = 1852
    head[b:b + n] = bootcfg(bytes(head[b:b + n]))
    assert len(head) == ISO_BYTES
    out = os.path.join(a.work, 'minix-lab.iso')
    with open(out, 'wb') as g:
        g.write(head)
        g.write(b'\0' * (ISO_BYTES - len(head)))
        for img in images:
            g.write(open(img, 'rb').read())
        assert g.tell() == off, (g.tell(), off)
    print('이미지 %s  %.1f MB' % (out, off / 1e6))

    z = a.out
    os.makedirs(os.path.dirname(os.path.abspath(z)) or '.', exist_ok=True)
    subprocess.run(['zstd', '-19', '-T0', '-f', '-q', '--no-progress', '-o', z, out], check=True)
    with open(z + '.size', 'w') as g:
        g.write('%d\n' % off)
    print('압축 %s  %.1f MB (해제 %.1f MB)' % (z, os.path.getsize(z) / 1e6, off / 1e6))


if __name__ == '__main__':
    main()
