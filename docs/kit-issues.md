# kit-issues — 키트(lab-kit) 복사본에 적용한 차이

**현재 사이트 쪽 패치는 없다.** 1번과 3번은 2026-12-06 에 키트에 반영되었고(`lab-kit/README.md` §3.2 의 `modemLines`,
§3.6 의 심볼 인식), `sh lab-kit/kit-sync.sh "$SITE"` 를 다시 실행해도 그대로다. 패치를 다시 적용하던 `scripts/kit-patch.py` 는
할 일이 없어져 지웠다. 아래는 기록으로 남긴다.

## 1. 모뎀 선(modemLines) — `js/vm.js` `js/lab.js` `tests/guest.mjs` — **키트에 반영됨(2026-12-06)**

- **증상**: MINIX 3.3.0 의 직렬 회선(tty00)에서 글자가 하나도 나오지 않는다. 부팅은 끝난다.
- **원인**: v86 의 UART 는 모뎀 상태(CTS·DSR·DCD)를 0 으로 초기화한다. MINIX RS232 드라이버는
  `devready(rs) = (inb(MSR) | rs->cts) & MS_CTS`(`minix/drivers/tty/tty/arch/i386/rs232.c:99`)라
  CTS 가 없으면 `rs_write` 가 한 글자도 내보내지 않는다. 리눅스 게스트는 이 비트를 보지 않아서 다른 사이트에서는 드러나지 않았다.
- **패치**: `js/vm.js` 에 `globalThis.labVm.afterCreate(vm, emulator)` 를 추가하고, `js/lab.js`·`tests/guest.mjs` 가
  `new V86(...)` 직후에 호출한다. `machine.modemLines: true` 인 머신에서
  `emulator.bus.send("serial0-clear-to-send-input" | "…-data-set-ready-input" | "…-carrier-detect-input", true)` 를
  에뮬레이터를 만든 직후와 `emulator-started` 때마다 보낸다.
- **반영**: 키트의 `machine` 필드는 `modemLines`(기본 false)로 들어갔다. `labVm.afterCreate` 는 키트 `js/vm.js` 에 있고
  `js/lab.js`·`tests/guest.mjs` 가 `new V86(...)` 직후에 호출한다. 다른 네 사이트에도 같은 훅이 배포되었으니(값이 없으면 아무 일도 안 한다)
  리눅스 게스트에서 모뎀 선이 필요하면 `site.json` 에 `"modemLines": true` 만 적으면 된다.

## 2. init 이 getty 프로그램에 표준입출력을 연결해 주지 않는다 — 키트 결함 아님(게스트 쪽 사실)

`sbin/init/init.c` 의 `start_getty` 는 `execv` 만 한다. 표준입출력은 init 의 것(콘솔)이고, 회선을 여는 일은 getty 가 한다.
그래서 tty00 의 프로그램을 셸 스크립트로 바꿀 때는 스크립트가 `exec < /dev/$1 > /dev/$1 2>&1` 로 회선을 직접 연 뒤
`login -f root` 을 실행해야 한다(`scripts/image-overlay/etc/serial-shell`).

## 3. gen-src-index 의 심볼 인식 — 옛 스타일 함수 정의 — **키트에 반영됨(2026-12-06)**

`void do_period(m_ptr)` 처럼 인자의 형이 다음 줄에 있는 옛 정의는 함수로 인식되지 않았다
(`servers/rs/request.c:728`). 그래서 분석 항목의 `symbols` 에 쓰면 생성이 멈춰 뺐고, 글에서는 이름만 언급했다.
키트의 색인기가 2026-12-06 에 고쳐졌다: 서명과 `{` 사이의 매개변수 선언행을 인정하고, 주석 속 코드와 가짜 항목(매크로 호출을
함수로 적는 것)은 빼고, 같은 줄에 `{` 가 있는 한 줄짜리 정의도 본다. 이 사이트의 심볼은 259개 → 300개(`rs/manager.c` 의
`create_service`·`run_service` 등 27개, `tty.c` 7개, `rs/request.c` 3개). 규칙은 `lab-kit/README.md` §3.6, 시험은
`python3 scripts/gen-src-index.py --self-test`.

## 4. 알게 된 게스트 쪽 사실(키트 패치 없음)

- 키트의 `tests/guest.mjs` `sh()` 는 `echo <표식>$?` 뒤에 프롬프트 출력을 기다리는 방식이라 ash 에서 그대로 동작한다.
- 부팅 완료 판단은 `machine.ready` 문자열(`minix-lab: serial console ready`)으로 한다. 이 문자열은 이미지의 `/etc/motd` 에 넣은 것이다.
- `ps -al` 처럼 커서 이동 없이 출력되는 명령만 예제에 쓴다. `top` 같은 curses 화면은 xterm.js 에서 깨질 수 있다(시험하지 않음).
