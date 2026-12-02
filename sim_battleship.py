"""Симуляція ігор: імпортує Board і BattleshipAI з Battleship.py (tkinter замінено заглушкою).
Запуск: python sim_battleship.py <шлях до Battleship.py> [кількість ігор]"""
import sys, types, random, statistics, importlib.util, json
path = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 5000
for name in ("tkinter", "tkinter.messagebox"):
    sys.modules[name] = types.ModuleType(name)
sys.modules["tkinter"].messagebox = sys.modules["tkinter.messagebox"]
spec = importlib.util.spec_from_file_location("battleship", path)
bs = importlib.util.module_from_spec(spec); spec.loader.exec_module(bs)

class RandomAI:           # базова стратегія 1: випадкові клітинки
    def __init__(self, n=10):
        self.cells = [(x, y) for x in range(n) for y in range(n)]; random.shuffle(self.cells); self.hunted_cells = set()
    def get_next_move(self):
        while True:
            m = self.cells.pop()
            if m not in self.hunted_cells:
                self.hunted_cells.add(m); return m
    def update_result(self, *a): pass

class NoParityAI(bs.BattleshipAI):   # базова стратегія 2: hunt/target без парності
    def __init__(self, n=10):
        super().__init__(n)
        self.hunt_queue = [(x, y) for x in range(n) for y in range(n)]; random.shuffle(self.hunt_queue)

def play(ai_cls):
    board = bs.Board(); board.place_ships_randomly(); ai = ai_cls()
    shots = 0; seen = set()
    while not board.is_all_sunk():
        mv = ai.get_next_move()
        assert mv is not None, "get_next_move повернув None"
        assert mv not in seen, f"повторний постріл {mv}"
        seen.add(mv); shots += 1
        res, coords, halo = board.receive_shot(*mv)
        if res == "miss": ai.update_result(*mv, "miss")
        elif res == "sunk":
            ai.update_result(*mv, "sunk")
            for h in halo: ai.hunted_cells.add(h)   # як у ai_turn() гри
        else: ai.update_result(*mv, "hit")
        assert shots <= 100
    return shots

out = {}
for name, cls in (("Random", RandomAI), ("HuntTarget_noParity", NoParityAI), ("Project_AI", bs.BattleshipAI)):
    random.seed(12345)
    r = [play(cls) for _ in range(N)]
    r.sort()
    out[name] = dict(mean=statistics.mean(r), median=statistics.median(r), std=statistics.pstdev(r), min=r[0], max=r[-1],
                     p10=r[int(.1*N)], p90=r[int(.9*N)], le50=sum(x <= 50 for x in r)/N, gt80=sum(x > 80 for x in r)/N)
    print(name, {k: round(v, 3) for k, v in out[name].items()})
    if name == "Project_AI":
        hist = {}
        for x in r: hist[(x//10)*10] = hist.get((x//10)*10, 0) + 1
        print("hist", {k: round(v/N*100, 1) for k, v in sorted(hist.items())})
# ефективність: скільки з 100 клітинок потрібно в середньому; частка кораблів 20 клітинок -> влучань 20 з X пострілів
print("accuracy", {k: round(20/v["mean"]*100, 1) for k, v in out.items()})
json.dump(out, open("sim_results.json", "w"), indent=1)