-- psinfo.lua — /proc/<pid>/psinfo 를 읽어 프로세스 표를 찍는다. ps 명령이 읽는 것과 같은 파일이다.
-- 한 줄의 앞부분(fs/procfs/pid.c 의 pid_psinfo): 버전 종류(U/S) 엔드포인트 이름 상태 ...
local rows = {}
local f = io.popen("ls /proc")
for name in f:lines() do
  local p = io.open("/proc/" .. name .. "/psinfo")
  if p then
    local line = p:read("*l")
    p:close()
    local ver, typ, ep, pname, state = line:match("^(%d+)%s+(%a)%s+(-?%d+)%s+(%S+)%s+(%a)")
    if ver then table.insert(rows, { tonumber(ep), typ, pname, state }) end
  end
end
f:close()
table.sort(rows, function(a, b) return a[1] < b[1] end)
print(string.format("%5s  %s  %-10s %s", "ep", "T", "name", "state"))
for _, r in ipairs(rows) do
  print(string.format("%5d  %s  %-10s %s", r[1], r[2], r[3], r[4]))
end
print(#rows .. " entries")
