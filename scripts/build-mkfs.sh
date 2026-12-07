#!/bin/sh
# build-mkfs.sh — MINIX 3.3.0 의 mkfs.mfs(minix/usr.sbin/mkfs.mfs)를 리눅스(glibc)로 빌드한다.
#   sh scripts/build-mkfs.sh <소스 clone 의 minix/minix 디렉터리> <출력 디렉터리>
# 소스 clone 안에서 컴파일하지 않는다: 필요한 파일을 출력 디렉터리로 복사한 뒤 거기서 빌드한다.
set -e
SRC=$1
OUT=$2
[ -d "$SRC/usr.sbin/mkfs.mfs" ] || { echo "usage: $0 <clone>/minix <outdir>" >&2; exit 2; }
mkdir -p "$OUT"
cp "$SRC/usr.sbin/mkfs.mfs/mkfs.c" "$SRC/usr.sbin/mkfs.mfs/v3/"*.h "$OUT/"
cat > "$OUT/nbtool_config.h" <<'EOF'
EOF
cat > "$OUT/compat.h" <<'EOF'
/* glibc 로 mkfs.c 를 빌드하기 위한 NetBSD <sys/cdefs.h> 매크로 보강 */
#ifndef COMPAT_H
#define COMPAT_H
#include <sys/cdefs.h>
#ifndef __dead
#define __dead __attribute__((__noreturn__))
#endif
#ifndef __printflike
#define __printflike(a, b) __attribute__((__format__(__printf__, a, b)))
#endif
#ifndef __packed
#define __packed __attribute__((__packed__))
#endif
#ifndef __unused
#define __unused __attribute__((__unused__))
#endif
#ifndef __arraycount
#define __arraycount(__a) (sizeof(__a) / sizeof(__a[0]))
#endif
#ifndef __BEGIN_DECLS
#define __BEGIN_DECLS
#define __END_DECLS
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
static inline int issetugid(void) { return 0; }
#ifndef roundup
#define roundup(x, y) ((((x) + ((y) - 1)) / (y)) * (y))
#endif
#ifndef __UNCONST
#define __UNCONST(a) ((void *)(unsigned long)(const void *)(a))
#endif
#include <sys/sysmacros.h>
#endif
EOF
cd "$OUT" && unset __PYVENV_LAUNCHER__ && gcc -O2 -Wall -o mkfs.mfs mkfs.c -I. -include compat.h
echo "built $OUT/mkfs.mfs"
