# MINIX Lab — 작업 기록 (WORKLOG)

이 파일은 작업을 잃지 않기 위한 실행 기록이다. 맥락을 잃으면 이 파일부터 다시 읽는다.

- SITE: `~/lectures/minix/minix-lab/`
- scratch: `~/.cache/lab-kit-scratch/minix/` (`dl/` 내려받기, `scripts/` 실험 스크립트, `logs/` 결과)
  - 2026-12-05 기계 재부팅으로 `/tmp`가 지워졌다. 아래의 `/tmp/...` 경로는 **더 이상 없다**. 같은 이름으로 scratch 아래에 다시 만든다.
  - `/tmp/zc-scratch/minix/` → `~/.cache/lab-kit-scratch/minix/`
  - `/tmp/zc-ref/python-lab/` → `~/.cache/lab-kit-scratch/ref/python-lab/`
- 포트: 8131

## 상태 요약 (맨 위가 최신)

- [2026-12-05 네 번째 에이전트 — 마무리] **브라우저 확인까지 끝난 상태로 멈춤. 사이트는 장 1개(관찰)로 완전히 동작한다.**
  - 브라우저(ZCode 내장, 탭 1개, 닫음): 허브 렌더링, 장 페이지 상태 `부팅 중 → 준비됨`(약 43초), ▶ 로 `ps -ax` 실제 출력,
    `파일:줄 ↗` → 뷰어가 `sbin/init/init.c` 1325줄. 스크린샷 3장 `docs/screenshots/`. 서버(8131)는 멈췄다.
  - 확인 못 한 것: 심볼 칩 → 교차 참조 목록(뷰어가 열린 상태에서 `#sym=start_getty` 클릭에 주소 변화 없음), 브라우저 콘솔 오류, 직접 타이핑, screen 프로필.
  - 마지막 시험(내가 실행): boot-test 4/4, examples-test intro 4/4, pages-test 통과, gen-pages 링크 검사 통과.
  - 장 1 에 부팅 경로 분석 3개를 더함(→ 분석 항목 10): `minix/kernel/main.c:149-165`(kmain 의 부팅 이미지·모듈 개수 검사), `sbin/init/init.c:890-904`(/etc/rc 실행), `minix/servers/rs/main.c:34-84`(RS 루프).
    고친 오류: PID 1 은 사용자 공간 init, RS 는 PID 4(`ps` 의 `rs`)다(앞서 RS 라고 잘못 적은 글을 고쳤다).
  - `site.json` 히어로의 셋째 줄을 `ps -ax`(검증된 출력)로 바꿈(전엔 `service ls` 였는데 그 게스트에선 쓸모없는 명령).
  - scratch 정리: `work/exp/*.iso`(605 MB×4) 지움. 남긴 것: `work/img/`(마지막 빌드 중간물 357 MB), `work/mkfs-build/`, `scripts/`(harness·probe·mfs 등), `logs/`.
  - 다음 에이전트가 할 일: 장 2(예: IPC — 3.3.0 에서 IPC 는 `kernel/proc.c` 의 `do_ipc:534` `mini_send:804` `mini_receive:901`, 커널 쪽 분배는 `kernel/system.c` 의 `kernel_call:136`) →
    장 추가 절차: `examples-meta/<class>.json`·`class-notes/<class>.html`·`analysis/<class>.json`·`chapters.json`, 예제 파일은 `course/<class>/`에 두고 **이미지 다시 빌드**(course 는 이미지 안에 들어간다) → `cdromSize` 맞추기 → gen 3종 → 시험 3종.
    자가 치유 예제는 원인을 먼저 밝힐 것(`kill -9` 가 시스템 서비스에 안 먹히는 이유 — PM 의 신호 처리 쪽을 볼 것).

- [2026-12-05 네 번째 에이전트 — 사이트 동작] **이미지 + 키트 부팅 + 장 1 끝까지 됨.**
  - tty00 자동 로그인 해결: `/etc/ttys` 의 tty00 = `"/bin/sh /etc/serial-shell"`, 오버레이 `scripts/image-overlay/etc/serial-shell` 이
    `exec < /dev/$1 > /dev/$1 2>&1` 후 `exec /usr/bin/login -f root`. (init 의 `start_getty` 는 `execv` 만 하고 표준입출력은 콘솔로 남겨 둔다.)
    `/etc/profile` 끝에 `export PS1='minix-lab# '`, `/etc/motd` 에 `minix-lab: serial console ready` 표식(= `machine.ready`). 부팅 약 21~27초.
  - 이미지(코스 파일 포함): **80.7 MB → `images/minix-lab.iso.zst` 8.1 MB** (+ `.size` 80715776). `cdromSize` 는 `.size` 값과 같게.
  - 키트: `kit-sync.sh` 후 `python3 scripts/kit-patch.py "$SITE"`(모뎀 선, `js/vm.js afterCreate`; `docs/kit-issues.md`).
  - 장 1 `intro`(class `intro`): 예제 4(`what_runs_here` `process_map` `lua_hello` `lua_psinfo`), 분석 항목 7, `src/` 12파일.
  - 내가 돌린 시험: `boot-test` 4/4, `examples-test intro` 4/4, `pages-test` 통과, `gen-src-index`(259 심볼, 19 KB). 브라우저 확인은 아래 다음 항목.
  - 관찰: 게스트에서 `kill -9` 로 `/service/random` 을 죽여도 PID 110 이 그대로 남고 `service restart random` 은 `Device busy`(16). 자가 치유 예제는 넣지 않음(원인 미상).
    `ps` 는 처음에 빠뜨렸다가 `USR_BIN`에 추가(`ps`, `svrctl`). MINIX 3.3.0 에는 `kernel/ipc.c`·`servers/init` 가 없다(IPC 는 `kernel/system.c`, RS 는 `servers/rs/`).
  - 다음 할 일: 브라우저 확인+스크린샷, 장 추가(IPC·자가 치유), README 의 검증 범위 갱신.

- [2026-12-05 네 번째 에이전트 — 이미지 빌드 성공] **축소 이미지 빌드 스크립트 동작**: `$SITE/scripts/build-image.py`
  (형식: `python3 -I scripts/build-image.py --iso $SC/dl/iso-unpacked/minix_R3.3.0-588a35b.iso --mkfs $SC/work/mkfs-build/mkfs.mfs --out images/minix-lab.iso.zst --work $SC/work/img [--course course]`).
  결과: 루트 MFS 28.3 MB(748항목, 170파일, 26.8 MB), /usr MFS 45.6 MB(1093항목, 856파일, 39.7 MB), 하이브리드 ISO **80.2 MB → zstd -19 = 8.1 MB**.
  정책: 루트는 `/etc/mtree`, `/boot/minix*` 만 뺌. /usr 는 `tests install man benchmarks games ast mdec pkg` 제거, `/usr/bin` 은 허용 목록(`USR_BIN`, 약 90개: lua·vi·ps·top·ipcs… + 부팅용 devmand·syslogd·update·cdprobe·loadramdisk),
  `/usr/lib` 은 `*.so*`+pwdauth, `/usr/include/c++` 제거, `/usr/share` 는 terminfo·tabset·nvi·examples·locale·nls 만. `/usr/bin/lua`(793 KB 정적)가 있다 → 컴파일러 없이 예제는 lua 로.
  방식: ISO 앞 6 MiB(12288섹터)는 그대로 두고 MBR 파티션 표(항목 1·2)와 BOOT.CFG(timeout=1, 같은 길이)만 고침. mkfs 프로토타입 형식(`work/img/root.proto`)과 mkfs.mfs(-B 4096) 동작 확인.
  ISO9660 영역이 원본과 다른 섹터는 0(파티션 표)과 BOOT.CFG 4섹터뿐(`python3` 으로 대조). 만든 이미지는 `mfs.py find` 결과(종류·모드·소유자·크기·장치번호)와 대조한다(`verify()`).
  **부팅 확인**: 멀티유저까지 올라옴(VGA: "Welcome to MINIX", "Starting daemons: update syslogd."), 직렬은 아직 못 받음.
  실패한 것: (1) tty00 을 `"/usr/bin/login -f root"`로 → init 은 표준입출력을 콘솔로 남겨 두므로 login 이 tty00 에서 안 돌고 바로 죽음("getty repeating too quickly on port /dev/tty00").
  (2) 현재 시도 중: `/etc/ttys` 의 tty00 = `"/bin/sh /etc/serial-shell"` + 오버레이 `scripts/image-overlay/etc/serial-shell`(회선을 `exec < /dev/$1 > /dev/$1` 로 열고 `exec /usr/bin/login -f root`). 결과는 다음 기록 참조.
  차선책(키트 쪽): getty+login 을 그대로 두고(`tty00 "/usr/libexec/getty default" xterm on secure`, mA안으로 동작 확인됨) 사이트 복사본 `js/lab.js`·`tests/guest.mjs` 에 "직렬 출력이 `login:` 로 끝나면 `root\n` 보내기" 를 넣는다. 어느 쪽이든 모뎀 선(`serial0-clear-to-send-input` 등)은 키트 복사본 패치가 필요하다.
  메모: `zsh` 는 따옴표 없는 `$var` 를 단어 분리하지 않는다(`for n in $names` 가 한 번만 돈다). python 오류 뒤의 apport 추적은 무시.

- [2026-12-05 02:25 세 번째 에이전트 — 재개] 위 요약의 시각은 02:10 이지만 파일은 01:46 에 저장됐다(그 뒤 작업은 없음).
  시작 상태(직접 확인): `$SITE` 에는 `docs/WORKLOG.md` 만 있다(site.json·페이지 없음). scratch 의 `work/tree/usr` 는 **중간에 끊긴 부분 추출**(110 MB/1409파일)이니 쓰지 않는다.
  `work/mkfs-build/mkfs.mfs`(리눅스용 mkfs, 소스 복사본에서 빌드), `work/exp/*.iso`(605 MB 짜리 실험 ISO 4개, 지워도 됨) 가 있다.
  다음 순서: 이미지(트리 다시 추출 → 축소 → tty00 자동 로그인 → mkfs → 하이브리드 ISO → `.zst`) → 키트 `tests/guest.mjs` 로 부팅 → 장 1개 → src/ → 장 추가 → README.
- [2026-12-05 02:10 두 번째 에이전트] **공식 ISO 가 키트 v86 에서 부팅 + 직렬 셸(tty00) 동작 확인(모뎀 선 필요).**
  현재: 이미지 축소(mkfs) → 자동 로그인 → 키트 패치 → 장 1개 끝까지
- [대기] A2 소스 큐레이션, A3 내용 작성, B 키트 적용 (kit-sync)

## 사실 (직접 확인한 것)

### 내려받기 (2026-12-04 16:45~)
- `https://download.minix3.org/...` 는 인증서 SAN이 `blog/git/man/minix3.org/wiki/www.minix3.org` 뿐이라
  호스트 이름이 맞지 않는다(`curl: (60) no alternative certificate subject name matches`). **평문 HTTP로 200 OK**.
- `http://download.minix3.org/iso/minix_R3.3.0-588a35b.iso.bz2`: `Content-Length: 301656556` (약 287.7 MiB, bz2),
  `Last-Modified: Mon, 15 Sep 2014 12:40:15 GMT`, 서버 lighttpd/1.4.55, IP 66.147.238.215. 속도 약 220~400 KB/s.
- `/iso/` 목록: 3.3.0 의 `.bz2`와 `.torrent`가 있다. 3.2.1, 3.2.0, 3.1.x 계열도 있다.
- 공식 ISO는 HTTP이므로 체계적 무결성 보장은 없다. 게스트 VM 안에서만 실행하고, 소스는 GitHub 태그로 따로 확인했다.
- 내려받은 파일: `/tmp/zc-scratch/minix/dl/iso-official/minix_R3.3.0-588a35b.iso.bz2` (사라짐; 2026-12-05 00:50 다시 내려받는 중 → `~/.cache/lab-kit-scratch/minix/dl/iso-official/`)

### 소스 (2026-12-04 16:45~16:46)
- `git clone --depth 1 --branch v3.3.0 https://github.com/Stichting-MINIX-Research-Foundation/minix.git`
  → `/tmp/zc-scratch/minix/dl/src-v330/minix` (사라짐; 2026-12-05 다시 clone → `~/.cache/lab-kit-scratch/minix/dl/src-v330/minix`), `git rev-parse HEAD` = `588a35b9293dcbc89a45881940d00c2ae6d13801`,
  `git describe --tags --exact-match` = `v3.3.0`. (설계서의 커밋과 일치)

### v86 빌드 (`/tmp/zc-ref/python-lab/build/libv86.mjs`; 사라짐 → 키트 `lab-kit/assets/build/libv86.mjs`)에서 읽은 것
- 압축 이미지: `.zst`(zstd)만 지원, gzip은 없다. 비동기 로드가 아닌 매체(cdrom/hda/fda/…)는
  URL이 `.zst`로 끝나고 `size`(압축 해제后的 크기)를 주면 `zstd_decompress(size, data)`로 푼다.
- `multiboot` 옵션은 있지만 모듈을 하나(`initrd`)만 싣는다. MINIX 3.3.0은 부트 모듈이 11개(`mod01_ds`~`mod11_init`)라
  v86 multiboot 직접 부팅은 쓸 수 없다 → BIOS → (El Torito CD 또는 MBR) → MINIX 부트 모니터 경로를 쓴다.
- 공개 메서드: `serial_send_bytes`, `serial0_send`, `keyboard_send_text/keys/scancodes`, `screen_make_screenshot`,
  `screen_set_scale`, `create_file`, `read_file`, `save_state/restore_state`, `wait_until_vga_screen_contains` 등.
  Node.js에는 `screen_get_text`가 없다 → VGA 글자는 `screen-put-char` 버스 이벤트로 격자를 다시 만든다.
- 이벤트: `screen-put-char`, `screen-set-size`, `serial0-output-byte`, `serial0-input`, `emulator-started`,
  `download-progress`, `ide-read-start/end`, `ide-write-start/end`, `cpu-event-halt` 등.

### MINIX 3.3.0 CD 부팅 구조 (소스에서 읽음, 아직 실행 확인 전)
- `releasetools/release.functions:cd_root_changes()`가 만드는 `/boot.cfg`:
  `multiboot /kernel bootcd=1 cdproberoot=1 rootdevname=ram disable=inet` (+ `load=/mod01_ds` … `/mod11_init`), `timeout=10`.
- ISO는 ISO9660(El Torito: `bootxx_cd9660` → `/boot` = boot_monitor) 뒤에 MFS 파티션 3개(root p1, /usr p2, /home p3)가 이어지는 하이브리드다
  (`releasetools/x86_hdimage.sh`).
- `minix/drivers/storage/ramdisk/rc`(부트 램디스크의 rc): pci, input, pckbd, at_wini 드라이버 시작 →
  `cdproberoot`이면 `cdprobe`로 CD를 찾고 `loadramdisk ${cddev}p1` → 램디스크를 `/`로 마운트 → `exec /bin/sh /etc/rc`.
- `etc/rc`: `bootcd=1`이면 `mount -r ${cddev}p2 /usr`(읽기 전용 /usr).
- 커널 직렬 콘솔 변수: `cttyline`, `cttybaud`(`minix/include/minix/const.h:131,134`).
- 설치 프로그램은 `minix/commands/setup/setup.sh`(대화형, "Press ENTER for automatic mode, or type 'expert'").

## 2026-12-05 (두 번째 에이전트) — 재부팅 후 다시 시작

### 내려받기·검증 (01:00~01:06)
- `.iso.bz2` 301,656,556 B (Content-Length 와 일치, 692.8초, 435 KB/s). sha256 `cbd389e6c97fcc80104d1426259e759d7a67970cf2b36f97ef7d827f813419f8`
- 같은 서버의 `.torrent`(45.2 KB, piece 128 KiB × 2302)로 조각 해시 검증: **2302/2302 일치** (`scripts/torrent-verify.py`).
  토렌트도 같은 서버라 전송 중 손상만 잡는다(독립 출처 아님). minix3.org 의 별도 체크섬은 확인하지 못했다.
- 풀린 ISO: **605,581,312 B**, sha256 `389be8cbc2b74022671c082d0b88511b17e63b18003a14647b03331e3467b4c4`
  → `~/.cache/lab-kit-scratch/minix/dl/iso-unpacked/minix_R3.3.0-588a35b.iso`
- 소스 clone 다시 함: `dl/src-v330/minix`, HEAD `588a35b9…`, `v3.3.0` (일치)

### ISO 의 실제 구조 (바이트를 직접 읽음 — 위의 "파티션 3개" 기록을 고침)
- 섹터 0 = NetBSD MBR 부트 코드("NetBSD MBR boot" 문자열) + 파티션 표(활성 파티션 없음). El Torito(부트 카탈로그 섹터 19,
  no-emulation 4섹터 = `bootxx_cd9660` → ISO9660 의 `/BOOT` = boot_monitor 102,936 B).
- 파티션 표: **p1** type 0x81 LBA 0, 12,288섹터(6 MiB: ISO9660 2,659섹터/5,445,632 B + 채움), **p2** type 0x81 LBA 12,288, 69,800섹터
  (35,737,600 B = 루트 MFS), **p3** type 0x81 LBA 82,088, 1,100,688섹터(563,552,256 B = /usr MFS), p4 없음. **/home 파티션은 없다.**
- ISO9660 파일: BOOT, BOOT.CFG(1,852 B, 섹터 73), KERNEL(187,420), MOD01_DS…MOD11_INIT, README.TXT, VERSION.TXT
  ("This is Minix version 3.3.0 prepared Sun Sep 14 09:24:51 GMT 2014.")
- BOOT.CFG 의 메뉴: `multiboot /kernel bootcd=1 cdproberoot=1 rootdevname=ram disable=inet`, `timeout=10`, `load=/mod01_ds` … `/mod11_init`.
- MFS V3 수퍼블록(오프셋 1024): 루트 ninodes 855, imap 1, zmap 1, firstdatazone 18, block 4096, zones 8725, flags 1(clean).
  /usr: ninodes 8300, imap 1, zmap 5, firstdatazone 138, block 4096, zones 137,586.
  디스크 형식은 `minix/usr.sbin/mkfs.mfs/v3/{super.h,type.h,mfsdir.h}` 그대로: 아이노드 64 B(mode nlinks uid gid size atime mtime ctime zone[10]),
  디렉터리 항목 64 B(u32 ino + name[60]), 아이노드 n 은 표의 (n-1)번 슬롯.

### v86 부팅 실험 1·2 (`scripts/harness.mjs`, 결과 `logs/run-iso-01`, `logs/run-iso-02`)
- 명령: `node scripts/harness.mjs --out DIR --cdrom dl/iso-unpacked/minix_R3.3.0-588a35b.iso --mem 256`
- 부트 메뉴 10초 → `Loading /mod01_ds`…`/mod11_init` → `WARNING: 1 module failed to load`(부트 모니터가 찍음, 부팅에는 지장 없음)
  → 배너 `MINIX 3.3.0. (588a35b)` → `Started VFS: 9 worker thread(s)` → `PCI: ignoring bad value 0x7000 in sts for QEMU`
  → `Looking for boot CD…` `id_dma 0, dma_base 0xc028` → `Found.` → `Loading ramdisk from /dev/c0d2p1` → `/dev/ram is mounted on /`
  → `/usr on cd is /dev/c0d2p2` → `Multiuser startup in progress …` → `devmand error: could not open event file /sys/events bailing out`
  → `Starting services: random pty uds ipc log printer.` → `Starting daemons: update syslogd.` → `login:` (약 52초).
- 화면 키보드 입력(`keyboard_send_text`)으로 `root` 로그인(암호 없음) → `#`. `uname -a` → `Minix minix 3.3.0 Minix 3.3.0 (GENERIC) i386`.
- 게스트가 보는 CD 는 `/dev/c0d2`, 루트=`c0d2p1`, /usr=`c0d2p2`. **MINIX 3 에서 `p0` 이 파티션 표의 첫 항목이다**(마이너 번호: c0d2=10, p0=11, p1=12, p2=13;
  `lib/libblockdriver/drvlib.c` `parse_part_table()` 은 표를 정렬한 뒤 `device += 1`). 즉 p0=ISO9660 영역, p1=루트 MFS, p2=/usr MFS.
  게스트 안에서 `dd if=/dev/c0d2p1 bs=1024 skip=1 count=1 | od` 로 루트 수퍼블록(`57 03 …`)임을 확인했다(`logs/run-diag-part`).
  → 내 이미지도 **같은 표 구조(ISO 항목이 첫 번째)**를 쓴다.
- 직렬 출력 바이트 0 (공식 ISO 는 직렬 콘솔이 꺼져 있다).

### 소스에서 확인한 직렬 콘솔 사실 (v3.3.0)
- `cttyline`(=`SERVARNAME`, `minix/include/minix/const.h:131`)은 **커널 디버그 출력 전용**이다. `kernel/arch/i386/pre_init.c:52` 가
  `do_serial_debug` 를 켜고, TTY 드라이버는 그 회선을 초기화하지 않는다(`drivers/tty/tty/arch/i386/rs232.c:443`, 사용자 영역은 ENXIO).
  → 로그인 셸이 있는 진짜 직렬 콘솔로는 쓸 수 없다.
- 진짜 직렬 콘솔은 부트 변수 **`console=tty00`**: `drivers/tty/tty/tty.c` `set_console_line()`(344줄)이 TTY 의 `consoleline` 을 RS232 0 번으로
  바꾼다. 커널 메시지는 `kernel/utility.c` `kputc()` → `send_diag_sig()` → TTY 가 `consoleline` 에 출력한다. 즉 커널 메시지도 직렬로 나온다.
- 로그인을 열려면 `/etc/ttys` 의 `tty00` 줄을 `on` 으로(공식 ISO 는 `tty00 "" unknown off secure`). init 은 NetBSD init(`sbin/init/init.c`).
- 기능 키 덤프는 키보드 경로로만 촉발된다(TTY `do_fkey_ctl` → IS `do_fkey_pressed`, `servers/is/dmp.c:73`). 직렬 콘솔에서는 못 쓴다.

### 직렬 콘솔 실험 (01:25~02:10, `logs/run-exp-*`, `logs/run-m*`, `logs/run-diag-*`)
- 부트 메뉴 `timeout=1` 은 정상 동작한다(A안: login 까지 정상, 세 개 병렬 실행이라 63초).
- `console=tty00`(커널 콘솔을 직렬로)은 **부팅이 멈춘다**(B안: `WARNING: 1 module failed to load` 뒤 아무 출력 없음, 직렬 0 B).
  이유는 확정하지 않음 — 후보: `/dev/console`이 tty00 으로 바뀌면서 `console` getty 와 `tty00` getty 가 한 회선을 두고 충돌. 더 파고들지 않는다.
- `cttyline=0 cttybaud=115200` 는 커널 디버그 출력만 직렬로 나온다(C안: "MINIX 3.3.0. (588a35b)", "TTY: not initializing rs232 line 0 (in use by kernel)").
- **v86 의 UART 는 모뎀 상태 레지스터(MSR)를 0 으로 초기화한다(CTS·DSR·DCD 없음).** `libv86.mjs` 의 `function Hc(a,b,c){… this.modem_status=0 …}`.
  MINIX RS232 는 `devready(rs) = (inb(MSR) | rs->cts) & MS_CTS`(`rs232.c:99`)라 CTS 가 없으면 한 글자도 내보내지 않는다. 리눅스는 상관없어서 키트의 다른 사이트는 몰랐던 문제.
- 해법: 에뮬레이터 쪽에서 버스 이벤트로 모뎀 선을 올린다(`emulator.bus.send("serial0-clear-to-send-input", true)`, `…data-set-ready-input`, `…carrier-detect-input`).
  → `harness.mjs --modem`. 사이트에서는 키트 복사본(`js/vm.js`·`js/lab.js`·`tests/guest.mjs`)을 고쳐 machine 옵션으로 넣어야 한다(`docs/kit-issues.md` 에 기록).
- 모뎀 선을 올린 A안(VGA 콘솔 + `/etc/ttys` 의 `tty00` 을 getty on): **직렬로 로그인·셸 동작**(`logs/run-mA/serial.log`): `login: root` → `#`, `ls /`, `stty -a`
  (speed 115200 baud), `echo serial-echo-ok`. 입력도 된다(tty 가 IRQ 4 를 쓸 수 있다). 로그인 프롬프트는 약 48초.
- 남은 문제: `/etc/ttys` 의 tty00 형식이 `unknown` 이라 로그인 직후 "Terminal type? (unknown)" 을 물어 첫 명령을 TERM 으로 삼킨다 → 형식을 고쳐야 한다.
- 결정(현재): 이미지 하나에서 **VGA 콘솔(커널 메시지, 기능 키 덤프)과 직렬 tty00 셸을 함께** 제공한다. 표시 모드는 프로필로 고른다(기본 serial/xterm.js, 필요한 장은 screen).

### ISO 내용 크기 (`scripts/mfs.py find`, `scripts/agg.py`)
- 루트(35.4 MB 데이터): /boot/minix 4.86 MB, /service/memory 3.76 MB, /etc/services 2.78 MB, /boot/minix_default 2.43 MB, /etc/mtree 1.23 MB,
  정적 링크 바이너리들(/bin/sh 724 KB, ksh 567 KB, …). /bin/df 등은 존재.
- /usr(576.9 MB 데이터): /install/packages 173.4 MB(65개: clang-3.4nb1.tgz **97.4 MB**, python27 15.0 MB, perl 15.7 MB, binutils 9.1 MB, …),
  /tests 226 MB(kyua-cli 164.9 MB, atf 33.0 MB …), /man 약 18 MB, /share 약 15 MB, /pkg 약 11 MB, /include(894파일), /lib(271), /bin(320).
- 기본 이미지에는 clang 을 넣을 수 없다(97 MB gzip). binutils(9.1 MB tgz)는 가능.

### 도구 (scratch `scripts/`)
- `harness.mjs` Node v86 헤드리스 실행기(화면·직렬 기록, `--script` 로 입력). `--out DIR --cdrom PATH --mem 256 --seconds N --script FILE`
- `mfs.py` MFS 읽기(ls/find/cat/super/extract). `isofs.py` ISO9660 읽기 + 같은 길이 제자리 교체. `torrent-verify.py`, `agg.py`.

## 실험 스크립트
- `/tmp/zc-scratch/minix/scripts/harness.mjs` (사라짐; 다시 만들어야 함 → `~/.cache/lab-kit-scratch/minix/scripts/`) — Node.js v86 헤드리스 실행기.
  `node harness.mjs --out DIR --mem 256 --cdrom PATH --seconds 60 --script FILE`
  결과: `DIR/run.log`, `serial.log`, `screen-final.txt`.

## 교정 읽기 (2026-12-07)
- `analysis/intro.json` 10항목을 원본 소스와 대조해 7건을 고쳤다. [0] `getty repeating too quickly` 경고와 sleep 은 fork 뒤 자식이 실행한다. [1] 발췌 `1197-1204`→`1189-1206`(`setupargv` 머리부터), 심볼 `setupargv`·`construct_argv`. [2] `rs_write` 는 요청 바이트를 RS232 출력 버퍼에 복사하고 `rs_ostart` 를 부르는 함수이고 UART 에 쓰는 것은 `out_int`(rs232.c 815)다. [3] psinfo 종류는 `T/U/S`. [5] 발췌의 memcpy 는 `image`→`kinfo` 복사다. [6] 발췌 `890-904`→`883-920`(`runetcrc`, `execv` 917 포함). [9] 심볼 `do_period`.
- `class-notes/intro.html`: psinfo 종류에 `T` 추가. 다른 코드 인용(`prrecv`, 커널 태스크 번호, `do_period`·`restart_service`·`kmain`·`start_getty`·`devready`)은 소스와 맞다.
- 검증: `node scripts/gen-pages.mjs` 와 `node tests/pages-test.mjs` 모두 통과.
