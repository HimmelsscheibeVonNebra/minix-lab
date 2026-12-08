# MINIX Lab — 브라우저에서 부팅하며 읽는 MINIX 3.3.0

[python-lab](https://himmelsscheibevonnebra.github.io/python-lab) 의 디자인·구조를 그대로 따르는 정적 강의 사이트다.
각 장 페이지 안에서 **v86(x86 에뮬레이터, WebAssembly)** 이 MINIX 3.3.0 을 띄우고, 직렬 터미널(xterm.js)로 루트 셸을 준다.
▶ 단계를 누르면 명령이 게스트에 입력되고, 그 아래에서 그 명령과 관련된 **원본 소스(v3.3.0 태그, 커밋 `588a35b`)** 를
실제 줄 번호가 붙은 발췌로 읽는다. 식별자를 누르면 정의·사용 위치로 건너간다.

> 공개 주소는 <https://himmelsscheibevonnebra.github.io/minix-lab/> 이다(GitHub Pages, 조직 저장소 `HimmelsscheibeVonNebra/minix-lab`).

## 로컬에서 여는 법

```sh
cd minix-lab
python3 scripts/serve.py 8131          # Cache-Control: no-store + HTTP Range 지원 (file:// 로는 열 수 없다)
# 브라우저: http://127.0.0.1:8131/
```

장 페이지를 열면 가상 머신이 바로 부팅한다(약 20~30초, 페이지가 내려받는 것은 v86 약 2.3 MB + 이미지 8.1 MB; 사이트 전체 13 MB).
상태가 **준비됨**(초록 점)으로 바뀌면 ▶ 버튼을 누르거나 터미널에 직접 입력한다.
루트 셸이고 암호는 없다. 에뮬레이터는 **탭이 화면을 그리는 동안만** 돈다.

## 구성

```text
site.json                 사이트 설정(머신: cdrom 이미지, 직렬 콘솔, 부팅 완료 표식, 테마)
chapters.json             목차(장 id · 제목 · 장을 이루는 class)
examples-meta/<class>.json  예제: ▶ 단계(cmd·note), 기대 출력(expect), 느린 단계(slow)
class-notes/<class>.html   강의 내용(허용 태그만 쓰는 HTML 조각)
analysis/<class>.json      소스 분석: src/ 파일·줄 범위·심볼·해설
course/                   게스트의 /home/student 로 들어가는 예제 파일(이미지 빌드 때 포함)
src/  src.manifest.json   분석 대상 원본 소스(v3.3.0 에서 큐레이션) — 읽기 전용
images/minix-lab.iso.zst  게스트 이미지(+ .size = 압축을 푼 바이트 수)
scripts/build-image.py    이미지 빌드(아래)
tests/                    boot-test.mjs · examples-test.mjs · pages-test.mjs (+ boot.json)
docs/                     WORKLOG.md(작업 기록) · kit-issues.md(키트와의 차이)
css/ js/ build/ bios/ vendor/  lab-kit 에서 복사한 실행 파일(아래 "키트")
```

데이터 형식(필드·허용 태그·심볼 이름 규칙)은 공용 키트 문서 `../lab-kit/README.md` §3 이 기준이다.

## 게스트 환경 (정확한 버전)

| 항목 | 값 |
|---|---|
| 커널 | MINIX 3.3.0, `uname -a` → `Minix minix 3.3.0 Minix 3.3.0 (GENERIC) i386` (588a35b, 공식 CD 의 KERNEL·부트 모듈 `mod01_ds`…`mod11_init`) |
| 디스크 | CD 이미지 하나(`c0d2`): p0 = ISO9660(부트 모니터·커널·모듈), p1 = 루트 MFS(램 디스크로 마운트, 쓰기 가능), p2 = `/usr` MFS(읽기 전용) |
| 메모리 | 256 MB |
| 콘솔 | 직렬 `tty00`(115200 8N1), `TERM=xterm`, 자동 로그인 루트 셸 `/bin/sh`(NetBSD ash, `set -o emacs`), 프롬프트 `minix-lab# ` |
| 사용자 공간 | NetBSD 기반 정적 바이너리. `ps` `top` `ipcs` `vi` `lua`(5.1.5) `awk` `sed` 등 /usr/bin 80여 개 |
| 없는 것 | **C 컴파일러 없음**(clang 패키지 97 MB → 이미지 한도 초과), 네트워크 없음(`disable=inet`), 9p 없음(파일 올리기/내리기 불가) |

## 내용 고치는 법

1. `examples-meta/<class>.json`: `examples[].steps[].cmd` 가 ▶ 단계다. 명령은 짧게(에뮬레이터는 실제 PC 보다 수십 배 느리다), 오래 걸리는 예제는 `"slow": true`.
2. `class-notes/<class>.html`: `<h2>…` HTML 조각. `<code>심볼</code>` 가 소스 인덱스에 있으면 뷰어로 연결된다.
3. `analysis/<class>.json`: `file`(src/ 기준)·`lines`(`"N-M"`)·`symbols`(소스 인덱스의 정확한 식별자)·`text`.
4. 새 소스 파일은 `src/` 에 두고 `src.manifest.json` 의 해당 영역에 적는다.
5. 게스트 안의 예제 파일은 `course/<class>/…` 에 두고 **이미지를 다시 빌드**한다(아래).

```sh
sh <lab-kit>/kit-sync.sh "$PWD"   # 키트 갱신 때(사이트 쪽 패치는 없다: docs/kit-issues.md)
python3 scripts/gen-src-index.py                        # src-index.json
node scripts/gen-pages.mjs                              # index.html, <장>/index.html
node tests/pages-test.mjs                               # 링크·발췌 검사
node tests/boot-test.mjs                                # 부팅 + tests/boot.json
node tests/examples-test.mjs <class>                    # 예제 단계를 전부 실제로 실행
```

## 이미지 다시 만들기

공식 ISO(`minix_R3.3.0-588a35b.iso`, 605,581,312 B, sha256 `389be8cb…b4c4`)에서 불필요한 것을 빼고
루트·`/usr` MFS 를 새로 만든 뒤, ISO 앞 6 MiB(MBR·El Torito·ISO9660)는 그대로 두고 이어 붙인다.
부팅 경로(bootxx_cd9660 → 부트 모니터 → 커널 + 모듈)는 원본과 같다. 바뀐 것은 MBR 파티션 표와 `BOOT.CFG`(`timeout=1`)뿐이다.

```sh
SC=<작업 디렉터리>(예: ~/scratch/minix)     # ISO: $SC/dl/iso-unpacked/, 소스 clone: $SC/dl/src-v330/minix
# 1) 리눅스용 mkfs.mfs (MINIX 소스 minix/usr.sbin/mkfs.mfs 를 복사한 뒤 거기서 빌드; clone 안에서 컴파일하지 않는다)
sh scripts/build-mkfs.sh "$SC/dl/src-v330/minix/minix" "$SC/work/mkfs-build"
# 2) 이미지 (ISO 안의 내용은 읽기만 한다; python3 -I)
python3 -I scripts/build-image.py --iso "$SC/dl/iso-unpacked/minix_R3.3.0-588a35b.iso" \
    --mkfs "$SC/work/mkfs-build/mkfs.mfs" --course course --out images/minix-lab.iso.zst --work "$SC/work/img"
# 3) site.json 의 machine.cdromSize 를 images/minix-lab.iso.zst.size 값으로 맞춘다
```

무엇을 남길지는 `scripts/build-image.py` 의 `ROOT_DROP`·`USR_BIN`·`USR_SHARE_KEEP` 에 있다.
게스트 쪽 설정 바꾸기: `scripts/image-overlay/etc/serial-shell`(tty00 자동 로그인), `build-image.py` 의 `MOTD`·`TTY00_LINE`.

크기: 루트 28.3 MB + /usr 46.1 MB + ISO 영역 6 MiB = **80,715,776 B → `minix-lab.iso.zst` 8,140,524 B**(zstd -19).
GitHub Pages 한도(사이트 1 GB, 파일 하나 100 MB) 안에 든다.

## 시험

`node tests/boot-test.mjs`, `node tests/examples-test.mjs <class>`, `node tests/pages-test.mjs` — 브라우저 없이 v86 으로
페이지와 같은 머신·프로필로 부팅한다. 결과와 검증 범위는 아래.

## 라이선스와 출처

- **v86** — BSD-2-Clause (`build/LICENSE.v86`).
- **xterm.js** — MIT (`vendor/xterm/`).
- **SeaBIOS / VGA BIOS** (`bios/`) — LGPL-3.0 (`build/` 의 라이선스 파일 참조).
- **MINIX 3** — 소스 clone 최상위 `LICENSE`: "Copyright (c) 1987, 1997, 2006, Vrije Universiteit, Amsterdam, The Netherlands.
  All rights reserved." 소스 재배포는 저작권 표시·이 조건·아래 면책 문구를 유지해야 하고, 바이너리 재배포는 저작권 표시·조건·면책 문구를
  재현해야 하며, "Neither the name of the Vrije Universiteit nor the names of its contributors may be used to endorse or promote
  products derived from this software without specific prior written permission." 같은 파일은 일부 추가 소프트웨어가 GPL 이며
  그 조건을 지켜야 한다고 적고 있다. `src/` 와 게스트 이미지의 사용자 공간(NetBSD 기반, `The NetBSD Foundation, Inc. All rights reserved.`
  및 캘리포니아대 리전트 표시)은 각 파일의 머리말에 적힌 라이선스를 따른다. 원문: `LICENSES/MINIX-LICENSE.txt`(소스 clone 최상위의 `LICENSE`).
- 게스트 이미지는 공식 ISO(`http://download.minix3.org/iso/minix_R3.3.0-588a35b.iso.bz2`)에서 만든 2차 파생물이다.
- `src/` 원본 소스: <https://github.com/Stichting-MINIX-Research-Foundation/minix> 태그 `v3.3.0` (커밋 `588a35b9293dcbc89a45881940d00c2ae6d13801`).
- 사이트 디자인·키트(`css/ js/ build/ bios/ vendor/ scripts/ tests/`): python-lab 구조를 따르는 공용 `lab-kit`.

## 검증 범위

**내가 직접 실행해 통과한 것** (2026-12-05, Node.js v24, 브라우저는 ZCode 내장 브라우저 하나)

| 시험 | 결과 |
|---|---|
| `node tests/boot-test.mjs` | 부팅 21~27초, `boot.json` 4/4 (`uname -a`, `TERM=xterm`, `lua -v`, `ls /home/student`) |
| `node tests/examples-test.mjs intro` | 예제 4/4 통과(단계 8개를 전부 실제로 입력·실행) |
| `node tests/pages-test.mjs` | 생성된 페이지의 로컬 링크·`#ex=`·`#src=`·`#sym=`·발췌가 모두 실제 파일·줄·심볼과 일치 |
| 브라우저 | 허브(히어로·사용법·장 카드) 렌더링; 장 페이지에서 상태가 **부팅 중 → 준비됨**(약 43초)으로 바뀜; ▶ 를 누르자 `ps -ax` 가 터미널에 입력되고 실제 출력이 보임; `파일:줄 ↗` 을 누르자 소스 뷰어가 `sbin/init/init.c` 1325줄을 열음. 스크린샷 3장: `docs/screenshots/` |

이미지 쪽: 만든 이미지의 파일 목록(종류·모드·소유자·크기·장치 번호)을 원본과 대조하고, ISO9660 영역이 원본과 다른 섹터는
파티션 표(섹터 0)와 `BOOT.CFG` 4섹터뿐임을 바이트 단위로 확인했다.

**하지 않은 것 / 약한 것**

- 터미널에 **직접 타이핑**하는 것은 브라우저에서 시험하지 않았다(▶ 버튼만). 브라우저 콘솔 오류 유무도 따로 보지 않았다.
- 소스 뷰어의 **심볼 칩 → 정의·사용 목록**은 브라우저에서 확인하지 못했다(뷰어가 열린 상태에서 `#sym=start_getty` 링크를 눌렀을 때 주소가 바뀌지 않았다). `파일:줄` 링크는 확인했다.
- **VGA 콘솔(`screen` 프로필)** 은 이 이미지로 시험하지 않았다(`site.json` 에 설정만 있다). 커널 메시지·기능 키 덤프는 그쪽에만 나온다.
- **자가 치유**(드라이버를 죽이고 RS 가 되살리는 것)는 게스트에서 관찰하지 못했다: `kill -9` 로 `/service/random` 을 죽여도 PID 가 그대로 남았고 `service restart random` 은 `Device busy` 를 돌려주었다. 원인은 밝히지 않았다. 장 1 에서는 코드(`restart_service`, `do_period`)만 읽는다.
- 게스트 안에서 C 컴파일은 불가능하다. 예제는 셸 명령과 Lua 5.1 스크립트뿐이다. 설계서의 "커널 수정 실습" 계열 장은 지금 이미지로는 되지 않는다.
- 오래 두고 쓰는 안정성, 여러 브라우저, 모바일, GitHub Pages 에 올린 뒤의 동작은 보지 않았다.
- 공식 ISO 는 평문 HTTP 로 받았고 체크섬은 같은 서버의 토렌트 조각(2302/2302)으로만 검증했다.

## 사용자가 정할 것

1. **이미지 크기와 컴파일러**: 지금은 8.1 MB(압축)이고 C 컴파일러가 없다. clang 패키지 하나가 압축으로 97 MB 라 GitHub Pages 의 파일 한도(100 MB)와 맞물려 있다. 컴파일 실습을 원하면 (a) clang·python 등을 넣고 이미지를 100 MB 안으로 맞추는 대신 받는 분량을 크게 늘리거나, (b) 예제 바이너리를 호스트에서 교차 컴파일해 넣거나(이번 실행에서는 하지 않았다), (c) 지금처럼 명령·Lua 중심으로 갈지 고르야 한다.
2. **장 목록**: 설계서(`../minix-챕터-설계.md`)의 30장 가운데 지금은 1장(관찰)만 있다. 어느 장을 먼저 만들지.
3. **기본 표시**: 지금 기본은 직렬 콘솔(xterm.js)이다. 커널 메시지가 보이는 VGA 콘솔을 기본으로 바꿀지.
