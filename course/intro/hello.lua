-- hello.lua — MINIX 게스트 안에서 도는 첫 Lua 스크립트
print("hello from " .. _VERSION .. " on MINIX")
print("TERM=" .. (os.getenv("TERM") or "?") .. "  clock=" .. string.format("%.2f", os.clock()))
local f = assert(io.open("/proc/uptime"))
print("uptime(s)=" .. f:read("*l"))
f:close()
