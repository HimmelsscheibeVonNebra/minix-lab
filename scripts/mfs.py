#!/usr/bin/env python3
"""mfs.py — MINIX 파일 시스템(MFS) V1/V2/V3 읽기·쓰기 (실험용, 표준 라이브러리만).

디스크 형식은 MINIX 3.3.0 소스의 아래 파일을 그대로 옮긴 것이다.
  minix/usr.sbin/mkfs.mfs/v3/{super.h,type.h,mfsdir.h,const.h}  (V2/V3 디스크 아이노드·수퍼블록)
  minix/usr.sbin/mkfs.mfs/{v1,v2,v2l,v3}/...                      (V1/V2 변형)
  minix/fs/mfs/super.c, inode.c, read.c, write.c, stadir.c        (서버 쪽 해석)

사용:
  python3 -I mfs.py ls    IMAGE OFFSET            루트 목록
  python3 -I mfs.py ls    IMAGE OFFSET /usr/bin   한 디렉터리 목록(크기·모드·링크·소유)
  python3 -I mfs.py find  IMAGE OFFSET [PREFIX]   전체 파일 목록(타입 모드 uid gid size nlink path)
  python3 -I mfs.py cat   IMAGE OFFSET /etc/ttys
  python3 -I mfs.py super IMAGE OFFSET
  python3 -I mfs.py extract IMAGE OFFSET DEST    전체를 DEST 디렉터리로 풀어 쓴다(새 디렉터리)
"""
import os
import stat
import struct
import sys

SUPER_MAGIC_V1 = 0x137F
SUPER_MAGIC_V2 = 0x2468
SUPER_MAGIC_V2L = 0x2478   # V2 with 30-char names
SUPER_MAGIC_V3 = 0x4D5A

S_IFMT = 0o170000
DIR = 0o040000
REG = 0o100000
LNK = 0o120000
CHR = 0o020000
BLK = 0o060000
FIFO = 0o010000
SOCK = 0o140000


class Super:
    def __init__(self, raw):
        (self.s_ninodes, self.s_nzones, self.s_imap_blocks, self.s_zmap_blocks,
         self.s_firstdatazone_old, self.s_log_zone_size, self.s_flags, self.s_max_size,
         self.s_zones, self.s_magic) = struct.unpack_from('<IHhhHHhiIh', raw, 0)
        self.s_pad2, self.s_block_size_raw, self.s_disk_version = struct.unpack_from('<hHb', raw, 26)
        self.is_v1 = self.s_magic == SUPER_MAGIC_V1
        self.is_v3 = self.s_magic == SUPER_MAGIC_V3
        if self.is_v1:
            self.block_size = 1024
            self.zone_size = 1024 << self.s_log_zone_size
            self.inode_size = 32
            self.dir_entry_size = 32       # u16 ino + name[30]
            self.nr_dzones, self.nr_tzones = 7, 9
            self.uid_gid_8bit = True
            self.s_nzones_eff = self.s_nzones
        elif self.is_v3:
            self.block_size = self.s_block_size_raw
            self.zone_size = self.block_size << self.s_log_zone_size
            self.inode_size = 64
            self.dir_entry_size = 64       # u32 ino + name[60]
            self.nr_dzones, self.nr_tzones = 7, 10
            self.uid_gid_8bit = False
            self.s_nzones_eff = self.s_zones
        else:
            self.block_size = 1024
            self.zone_size = 1024 << self.s_log_zone_size
            self.inode_size = 64 if self.s_log_zone_size or True else 32
            self.dir_entry_size = 64 if self.s_magic == SUPER_MAGIC_V2L else 32
            self.nr_dzones, self.nr_tzones = 7, 10
            self.uid_gid_8bit = False
            self.s_nzones_eff = self.s_zones
        self.firstdatazone = self.s_firstdatazone_old
        self.blocks_per_zone = self.zone_size // self.block_size
        self.inodes_per_block = self.block_size // self.inode_size

    def __repr__(self):
        return (f"ninodes={self.s_ninodes} imap={self.s_imap_blocks} zmap={self.s_zmap_blocks} "
                f"firstdatazone={self.s_firstdatazone_old} log_zone_size={self.s_log_zone_size} "
                f"flags={self.s_flags} max_size={self.s_max_size} zones={self.s_nzones_eff} "
                f"magic={self.s_magic:#06x} block_size={self.block_size} disk_version={self.s_disk_version}")


class Inode:
    __slots__ = ("num", "i_mode", "i_nlinks", "i_uid", "i_gid", "i_size", "i_atime", "i_mtime",
                 "i_ctime", "i_zone", "raw")


class Mfs:
    """IMAGE 의 OFFSET 바이트 위치에서 시작하는 MFS 파일 시스템."""

    def __init__(self, path, offset=0, writable=False):
        self.f = open(path, 'r+b' if writable else 'rb')
        self.offset = offset
        self.f.seek(offset + 1024)
        self.sb = Super(self.f.read(64))
        sb = self.sb
        self.inode_map_block = 2 if not sb.is_v1 else 2
        self.zone_map_block = self.inode_map_block + sb.s_imap_blocks
        self.inode_table_block = self.zone_map_block + sb.s_zmap_blocks
        self.inode_blocks = (sb.s_ninodes + sb.inodes_per_block - 1) // sb.inodes_per_block
        # 데이터 영역은 존 번호로 주소를 정한다: 존 z 는 블록 (z << log_zone_size)
        self.n_blocks_total = sb.s_nzones_eff if sb.is_v1 else (sb.s_nzones_eff << sb.s_log_zone_size)

    # ---- 기본 접근 ----
    def block(self, b):
        self.f.seek(self.offset + b * self.sb.block_size)
        return self.f.read(self.sb.block_size)

    def zone(self, z):
        if z == 0:
            return b'\0' * self.sb.zone_size
        return self.block(z << self.sb.s_log_zone_size)

    def inode(self, n):
        """아이노드 번호 n (1 부터). n 번은 표의 (n-1) 번째 슬롯에 있다."""
        sb = self.sb
        pos = self.offset + (self.inode_table_block * sb.block_size) + (n - 1) * sb.inode_size
        self.f.seek(pos)
        raw = self.f.read(sb.inode_size)
        ino = Inode()
        ino.num = n
        ino.raw = raw
        if sb.inode_size == 32:
            mode, nlinks, uid, gid, size, atime, mtime, ctime = struct.unpack_from('<BBBBIIII', raw, 12)
            ino.i_mode, ino.i_nlinks, ino.i_uid, ino.i_gid = struct.unpack_from('<HHHH', raw, 0)
            ino.i_size = size
            ino.i_atime, ino.i_mtime, ino.i_ctime = atime, mtime, ctime
            ino.i_zone = list(struct.unpack_from('<%dI' % sb.nr_tzones, raw, 20)) if False else None
            if sb.is_v1:
                # V1: mode nlinks(16) uid(16) size(32) time(32) gid(8) nlinks?? -> 2+2+2+4+4+1+1+18 = 32
                zone_fmt = '<18H'
                ino.i_zone = list(struct.unpack_from(zone_fmt, raw, 14))
                ino.i_gid = raw[12] | (raw[13] << 8)
                ino.i_nlinks = struct.unpack_from('<H', raw, 2)[0]
        else:
            (ino.i_mode, ino.i_nlinks, ino.i_uid, ino.i_gid, ino.i_size, ino.i_atime, ino.i_mtime,
             ino.i_ctime) = struct.unpack_from('<HHhhIIII', raw, 0)
            ino.i_zone = list(struct.unpack_from('<%dI' % sb.nr_tzones, raw, 24))
        return ino

    def inode_offset(self, n):
        sb = self.sb
        return self.offset + self.inode_table_block * sb.block_size + (n - 1) * sb.inode_size

    # ---- 존 목록 ----
    def zones_of(self, ino):
        """파일의 존 번호를 파일 순서대로 돌려준다(마지막 존은 파일 끝까지만 쓰일 수 있다)."""
        sb = self.sb
        zsize = sb.zone_size
        nzones = (ino.i_size + zsize - 1) // zsize
        out = []
        nd = sb.nr_dzones
        per_ind = zsize // 4

        def read_ind(z, level):
            data = self.zone(z)
            return list(struct.unpack('<%dI' % (len(data) // 4), data))

        z = list(ino.i_zone)
        for i in range(min(nd, nzones)):
            out.append(z[i])
        if nzones <= nd:
            return out
        # 단일 간접
        single = read_ind(z[nd], 1)
        need = nzones - nd
        for v in single[:need]:
            out.append(v)
        need -= len(single[:need])
        if need <= 0:
            return out
        # 이중 간접
        dbl = read_ind(z[nd + 1], 2)
        for iz in dbl:
            if need <= 0:
                break
            if iz == 0:
                out.extend([0] * min(per_ind, need))
                need -= min(per_ind, need)
                continue
            sub = read_ind(iz, 1)
            out.extend(sub[:need])
            need -= len(sub[:need])
        return out

    def read_file(self, ino):
        data = b''
        for z in self.zones_of(ino):
            data += self.zone(z)
        return data[:ino.i_size]

    def readdir(self, ino):
        data = self.read_file(ino)
        esz = self.sb.dir_entry_size
        out = []
        for off in range(0, len(data) - esz + 1, esz):
            if esz == 64:
                num, name = struct.unpack_from('<I60s', data, off)
            elif self.sb.s_magic == SUPER_MAGIC_V2L:
                num, name = struct.unpack_from('<H62s', data, off)
            else:
                num, name = struct.unpack_from('<H30s', data, off)
            if num == 0:
                continue
            out.append((name.split(b'\0', 1)[0].decode('latin1'), num))
        return out

    def inplace(self, ino, new):
        """파일 내용을 이미 할당된 존 안에서만 바꾼다(길이는 존 용량 이내에서 자유)."""
        zones = self.zones_of(ino)
        cap = len(zones) * self.sb.zone_size
        if len(new) > cap:
            raise ValueError(f'inplace: {len(new)} bytes > allocated {cap}')
        for i, z in enumerate(zones):
            chunk = new[i * self.sb.zone_size:(i + 1) * self.sb.zone_size]
            self.f.seek(self.offset + (z << self.sb.s_log_zone_size) * self.sb.block_size)
            self.f.write(chunk + b'\0' * (self.sb.zone_size - len(chunk)))
        ino.i_size = len(new)
        self.f.seek(self.inode_offset(ino.num) + 8)
        self.f.write(struct.pack('<I', len(new)))

    def lookup(self, path):
        ino = self.inode(1)
        parts = [p for p in path.split('/') if p]
        for p in parts:
            entries = self.readdir(ino)
            m = [n for (nm, n) in entries if nm == p]
            if not m:
                raise FileNotFoundError(path)
            ino = self.inode(m[0])
        return ino

    def walk(self, cb, ino=None, path=''):
        """파일·디렉터리를 모두 방문한다. cb(path, ino)."""
        if ino is None:
            ino = self.inode(1)
        cb(path, ino)
        if stat.S_ISDIR(ino.i_mode):
            for name, num in self.readdir(ino):
                if name in ('.', '..'):
                    continue
                self.walk(cb, self.inode(num), path + '/' + name)


def fmt_type(mode):
    t = mode & S_IFMT
    return {DIR: 'd', REG: '-', LNK: 'l', CHR: 'c', BLK: 'b', FIFO: 'p', SOCK: 's'}.get(t, '?')


def fmt_mode(mode):
    s = fmt_type(mode)
    for shift in (6, 3, 0):
        for bit, ch in ((4, 'r'), (2, 'w'), (1, 'x')):
            s += ch if (mode >> shift) & bit else '-'
    if mode & 0o4000:
        s = s[3] + 's' + s[4:] if False else s
    return s


def rdev(ino):
    if len(ino.i_zone or []) >= 2 and (ino.i_mode & S_IFMT) in (CHR, BLK):
        z = ino.i_zone
        # V2/V3: rdev 는 구역 배열 앞 두 16비트: major = zone[0] & 0xffff ... (MINIX 관례)
        return (z[0] & 0xFF, (z[0] >> 8) & 0xFF, z[0] >> 16, z[1] & 0xFFFF)
    return None


def main():
    cmd = sys.argv[1]
    path = sys.argv[2]
    off = int(sys.argv[3], 0)
    fs = Mfs(path, off)
    sb = fs.sb
    if cmd == 'super':
        print(repr(sb))
        print(f"inode_table_block={fs.inode_table_block} inode_blocks={fs.inode_blocks} "
              f"data_blocks={fs.n_blocks_total - sb.firstdatazone * sb.blocks_per_zone} "
              f"fs_bytes={(fs.n_blocks_total if not sb.is_v1 else sb.s_nzones_eff << sb.s_log_zone_size) * sb.block_size}"
              f" zone0_block={sb.firstdatazone}")
        return
    if cmd in ('ls', 'cat'):
        p = sys.argv[4] if len(sys.argv) > 4 else '/'
        ino = fs.lookup(p)
        if cmd == 'cat':
            sys.stdout.buffer.write(fs.read_file(ino))
            return
        if not stat.S_ISDIR(ino.i_mode):
            print(fmt_type(ino.i_mode), oct(ino.i_mode & 0o7777), ino.i_uid, ino.i_gid, ino.i_size, p)
            return
        for name, num in fs.readdir(ino):
            e = fs.inode(num)
            print(f"{fmt_mode(e.i_mode)} {e.i_nlinks:4d} {e.i_uid:5d}:{e.i_gid:<4d} {e.i_size:10d} {name}")
        return
    if cmd == 'find':
        prefix = sys.argv[4] if len(sys.argv) > 4 else ''

        def cb(p, ino):
            if p.startswith(prefix):
                typ = fmt_type(ino.i_mode)
                extra = ''
                if typ == 'l':
                    extra = ' -> ' + fs.read_file(ino).decode('latin1')
                if typ in 'cb':
                    extra = f' dev={rdev(ino)}'
                print(f"{typ} {ino.i_mode & 0o7777:04o} {ino.i_uid}:{ino.i_gid} {ino.i_nlinks} {ino.i_size} {p}{extra}")
        fs.walk(cb)
        return
    if cmd == 'inplace':
        fs = Mfs(path, off, writable=True)
        ino = fs.lookup(sys.argv[4])
        with open(sys.argv[5], 'rb') as g:
            fs.inplace(ino, g.read())
        print('inplace', sys.argv[4], 'size', ino.i_size)
        return
    if cmd == 'extract':
        dest = sys.argv[4]
        os.makedirs(dest, exist_ok=False)

        def cb(p, ino):
            if p == '':
                return
            target = dest + p
            typ = fmt_type(ino.i_mode)
            if typ == 'd':
                os.mkdir(target, 0o755)
            elif typ in ('-', 'l'):
                data = fs.read_file(ino)
                if typ == 'l':
                    os.symlink(data.decode('latin1'), target)
                else:
                    with open(target, 'wb') as g:
                        g.write(data)
            # 장치 노드·기타는 만들지 않는다(목록으로만 기록)
            if typ not in ('d', '-', 'l'):
                print(f"skip {typ} {p}{'' if typ not in 'cb' else ' dev=%s' % (rdev(ino),)}")
        fs.walk(cb)
        return
    raise SystemExit(__doc__)


if __name__ == '__main__':
    main()
