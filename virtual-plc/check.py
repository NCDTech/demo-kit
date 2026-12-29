"""Check that program.il.txt keeps its safety rules.  Usage: python check.py [program file]

The program is run on the PC, 0.1 s per scan. No real equipment is touched.
"""
import random
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
LINE = re.compile(r"(LOAD|AND|OR|OUT|SET|RST|TON|CTU)( NOT)? ([PMTC]\d+)(?: (\d+))?")

START, STOP, ESTOP_OK, RESET, SENSOR, OVERLOAD, DOOR_OPEN = (f"P0000{i}" for i in range(7))
RUN, FAULT, READY, MOTOR, COUNT = "M00000", "M00001", "T0000", "P00020", "C0000"
WARNING_SCANS = 30  # 3 s


def parse(text):
    steps = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        m = LINE.fullmatch(" ".join(line.split()))
        if not m:
            raise ValueError(f"{number}번째 줄을 읽지 못했습니다: {line.strip()}")
        op, inverted, device, preset = m.groups()
        if op in ("TON", "CTU") and not preset:
            raise ValueError(f"{number}번째 줄에 설정값이 없습니다: {line.strip()}")
        steps.append((op, bool(inverted), device, int(preset or 0)))
    return steps


class Plc:
    def __init__(self, steps):
        self.steps = steps
        self.bit = {ESTOP_OK: True}  # the emergency stop button is a normally closed contact
        self.value = {}
        self.before = {}

    def on(self, device):
        return self.bit.get(device, False)

    def scan(self):
        acc = False
        for op, inverted, d, preset in self.steps:
            v = self.on(d) != inverted
            if op == "LOAD":
                acc = v
            elif op == "AND":
                acc = acc and v
            elif op == "OR":
                acc = acc or v
            elif op == "OUT":
                self.bit[d] = acc != inverted
            elif op == "SET" and acc:
                self.bit[d] = True
            elif op == "RST" and acc:
                self.bit[d], self.value[d] = False, 0
            elif op == "TON":
                self.value[d] = min(self.value.get(d, 0) + 1, preset) if acc else 0
                self.bit[d] = self.value[d] >= preset
            elif op == "CTU":
                if acc and not self.before.get(d):
                    self.value[d] = self.value.get(d, 0) + 1
                self.before[d] = acc
                self.bit[d] = self.value.get(d, 0) >= preset

    def set(self, device, value, scans=1):
        self.bit[device] = value
        for _ in range(scans):
            self.scan()

    def push(self, device):
        self.set(device, True, 2)
        self.set(device, False)


def running(steps):
    p = Plc(steps)
    p.push(START)
    for _ in range(WARNING_SCANS + 5):
        p.scan()
    return p


def starts_after_warning(steps):
    p = Plc(steps)
    p.set(START, True)
    waited = 0
    while not p.on(MOTOR) and waited < 100:
        p.set(START, False)
        waited += 1
    return WARNING_SCANS - 1 <= waited < 100


def stops_at_once(device, value):
    def check(steps):
        p = running(steps)
        was = p.on(MOTOR)
        p.set(device, value)
        return was and not p.on(MOTOR)
    return check


def needs_reset(device, bad):
    def check(steps):
        p = running(steps)
        p.set(device, bad, 3)
        p.set(device, not bad, 3)
        p.push(START)  # start without reset
        for _ in range(50):
            p.scan()
        blocked = not p.on(MOTOR) and p.on(FAULT)
        p.push(RESET)
        for _ in range(50):
            p.scan()
        still = not p.on(MOTOR)  # reset alone must not move it
        p.push(START)
        for _ in range(50):
            p.scan()
        return blocked and still and p.on(MOTOR)
    return check


def reset_cannot_hide(device, bad):
    def check(steps):
        p = Plc(steps)
        p.bit.update({device: bad, RESET: True, START: True})
        for _ in range(60):
            p.scan()
            if p.on(RUN) or p.on(MOTOR):
                return False
        return True
    return check


def counts_only_while_moving(steps):
    p = Plc(steps)
    p.push(SENSOR)
    idle = p.value.get(COUNT, 0)
    p = running(steps)
    for _ in range(3):
        p.push(SENSOR)
    return idle == 0 and p.value.get(COUNT, 0) == 3


def random_buttons(steps):
    rng = random.Random(7)
    p, on_scans, moved = Plc(steps), 0, 0
    for _ in range(60000):
        for d, chance in ((START, .2), (STOP, .01), (RESET, .1), (SENSOR, .3), (OVERLOAD, .01), (DOOR_OPEN, .01)):
            p.bit[d] = rng.random() < chance
        p.bit[ESTOP_OK] = rng.random() > .01
        was_running = p.on(RUN)
        p.scan()
        on_scans = on_scans + 1 if p.on(RUN) else 0
        if p.on(RUN) and not was_running and not p.on(START):
            return False  # moved by itself
        if p.on(MOTOR):
            moved += 1
            bad = p.on(STOP) or p.on(OVERLOAD) or p.on(DOOR_OPEN) or not p.on(ESTOP_OK)
            if bad or on_scans < WARNING_SCANS:
                return False
    return moved > 0


def same_as_page(text):
    page = (HERE / "index.html").read_text(encoding="utf-8")
    inside = re.search(r'<textarea id="src"[^>]*>(.*?)</textarea>', page, re.S)
    return bool(inside) and inside[1].split() == text.split()


CHECKS = [
    ("시작을 누르면 3초 알린 뒤에 움직인다", starts_after_warning),
    ("정지를 누르면 바로 멈춘다", stops_at_once(STOP, True)),
    ("비상정지를 누르면 바로 멈춘다", stops_at_once(ESTOP_OK, False)),
    ("과부하가 걸리면 바로 멈춘다", stops_at_once(OVERLOAD, True)),
    ("안전 문을 열면 바로 멈춘다", stops_at_once(DOOR_OPEN, True)),
    ("비상정지를 풀어도 리셋과 시작을 눌러야 다시 움직인다", needs_reset(ESTOP_OK, False)),
    ("과부하가 풀려도 리셋과 시작을 눌러야 다시 움직인다", needs_reset(OVERLOAD, True)),
    ("비상정지 중에는 리셋과 시작을 함께 눌러도 움직이지 않는다", reset_cannot_hide(ESTOP_OK, False)),
    ("과부하 중에는 리셋과 시작을 함께 눌러도 움직이지 않는다", reset_cannot_hide(OVERLOAD, True)),
    ("움직일 때 지나간 제품만 센다", counts_only_while_moving),
    ("단추를 아무렇게나 6만 번 눌러도 위 조건을 지킨다", random_buttons),
]


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "program.il.txt"
    text = path.read_text(encoding="utf-8-sig")
    try:
        steps = parse(text)
    except ValueError as e:
        print(e)
        return 2
    failed = 0
    for name, check in CHECKS:
        ok = check(steps)
        failed += not ok
        print("통과" if ok else "실패", " ", name)
    if path == HERE / "program.il.txt" and not same_as_page(text):
        print("알림   index.html 안의 프로그램과 program.il.txt 가 다릅니다.")
    print(f"\n{len(CHECKS)}개 가운데 {len(CHECKS) - failed}개 통과")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
