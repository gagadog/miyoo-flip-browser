#!/bin/sh
# 交叉编译 miyoo-inputd（Miyoo Flip / RK3566 / aarch64）
#
# 需要一个 aarch64 的 Buildroot/glibc 工具链。默认使用
#   aarch64-buildroot-linux-gnu-gcc
# 也可以用 CC=... 指定，例如：
#   CC=/opt/miyoo/bin/aarch64-buildroot-linux-gnu-gcc ./build.sh
set -e
cd "$(dirname "$0")"
CC=${CC:-aarch64-buildroot-linux-gnu-gcc}
$CC -O2 -Wall -Wextra -o miyoo-inputd miyoo-inputd.c
file miyoo-inputd
