import tkinter as tk
from tkinter import messagebox
import random


class BattleshipAI:
    def __init__(self, board_size=10):
        self.size = board_size
        self.state = 'HUNT'
        self.hunted_cells = set()
        self.potential_targets = []
        self.current_ship_hits = []

        # Стратегія парності (шахова дошка)
        self.hunt_queue = [(x, y) for x in range(self.size) for y in range(self.size) if (x + y) % 2 == 0]
        random.shuffle(self.hunt_queue)

    def get_valid_neighbors(self, x, y):
        neighbors = [(x, y - 1), (x, y + 1), (x - 1, y), (x + 1, y)]
        return [(nx, ny) for nx, ny in neighbors if
                0 <= nx < self.size and 0 <= ny < self.size and (nx, ny) not in self.hunted_cells]

    def get_next_move(self):
        if self.state == 'HUNT':
            while self.hunt_queue:
                move = self.hunt_queue.pop()
                if move not in self.hunted_cells:
                    self.hunted_cells.add(move)
                    return move
        elif self.state in ['TARGET', 'DESTROY']:
            if self.potential_targets:
                move = self.potential_targets.pop()
                self.hunted_cells.add(move)
                return move
            else:
                self.state = 'HUNT'
                return self.get_next_move()

        # Fallback на випадок, якщо специфічні цілі вичерпані
        for x in range(self.size):
            for y in range(self.size):
                if (x, y) not in self.hunted_cells:
                    self.hunted_cells.add((x, y))
                    return (x, y)

    def update_result(self, x, y, result):
        if result == 'hit':
            self.current_ship_hits.append((x, y))
            if self.state == 'HUNT':
                self.state = 'TARGET'
                self.potential_targets = self.get_valid_neighbors(x, y)
            elif self.state in ['TARGET', 'DESTROY']:
                self.state = 'DESTROY'
                self.refine_targets_by_axis()
        elif result == 'sunk':
            self.state = 'HUNT'
            self.potential_targets.clear()
            self.current_ship_hits.clear()

    def refine_targets_by_axis(self):
        if len(self.current_ship_hits) < 2: return
        hits = sorted(self.current_ship_hits)
        is_horizontal = hits[0][0] != hits[1][0]
        self.potential_targets.clear()

        if is_horizontal:
            left_x, y = hits[0][0] - 1, hits[0][1]
            right_x = hits[-1][0] + 1
            if left_x >= 0 and (left_x, y) not in self.hunted_cells: self.potential_targets.append((left_x, y))
            if right_x < self.size and (right_x, y) not in self.hunted_cells: self.potential_targets.append(
                (right_x, y))
        else:
            x, top_y = hits[0][0], hits[0][1] - 1
            bottom_y = hits[-1][1] + 1
            if top_y >= 0 and (x, top_y) not in self.hunted_cells: self.potential_targets.append((x, top_y))
            if bottom_y < self.size and (x, bottom_y) not in self.hunted_cells: self.potential_targets.append(
                (x, bottom_y))


class Board:
    def __init__(self):
        self.size = 10
        self.ships = []
        self.grid = [[0] * self.size for _ in range(self.size)]

    def is_valid_placement(self, coords):
        for x, y in coords:
            if x < 0 or x >= self.size or y < 0 or y >= self.size:
                return False
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.size and 0 <= ny < self.size:
                        if self.grid[ny][nx] == 1:
                            return False
        return True

    def place_ship(self, coords):
        if self.is_valid_placement(coords):
            for x, y in coords:
                self.grid[y][x] = 1
            self.ships.append({'coords': coords, 'hits': 0})
            return True
        return False

    def place_ships_randomly(self):
        ship_sizes = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]
        for size in ship_sizes:
            placed = False
            while not placed:
                is_horizontal = random.choice([True, False])
                start_x = random.randint(0, self.size - 1)
                start_y = random.randint(0, self.size - 1)
                coords = [(start_x + i, start_y) if is_horizontal else (start_x, start_y + i) for i in range(size)]
                placed = self.place_ship(coords)

    def get_halo(self, coords):
        """Повертає всі клітинки навколо корабля (для обведення після знищення)"""
        halo = set()
        for x, y in coords:
            for dx in [-1, 0, 1]:
                for dy in [-1, 0, 1]:
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.size and 0 <= ny < self.size and (nx, ny) not in coords:
                        halo.add((nx, ny))
        return list(halo)

    def receive_shot(self, x, y):
        for ship in self.ships:
            if (x, y) in ship['coords']:
                ship['hits'] += 1
                if ship['hits'] == len(ship['coords']):
                    return 'sunk', ship['coords'], self.get_halo(ship['coords'])
                return 'hit', ship['coords'], []
        return 'miss', [], []

    def is_all_sunk(self):
        return len(self.ships) > 0 and all(ship['hits'] == len(ship['coords']) for ship in self.ships)


class BattleshipGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Морський бій проти ШІ")

        self.player_board = Board()
        self.ai_board = Board()
        self.ai_board.place_ships_randomly()  # ШІ розставляє випадково
        self.ai = BattleshipAI()

        self.player_buttons = []
        self.ai_buttons = []
        self.is_player_turn = False

        # Налаштування етапу розстановки
        self.setup_phase = True
        self.ships_to_place = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]
        self.current_ship_index = 0
        self.is_horizontal = True

        self.setup_ui()

    def setup_ui(self):
        main_frame = tk.Frame(self.root)
        main_frame.pack(padx=20, pady=20)

        player_frame = tk.LabelFrame(main_frame, text="Ваше поле", font=('Arial', 12, 'bold'))
        player_frame.grid(row=0, column=0, padx=20)
        self.player_buttons = self.create_grid(player_frame, is_player=True)

        ai_frame = tk.LabelFrame(main_frame, text="Поле ШІ", font=('Arial', 12, 'bold'))
        ai_frame.grid(row=0, column=1, padx=20)
        self.ai_buttons = self.create_grid(ai_frame, is_player=False)

        self.status_label = tk.Label(self.root, text="Етап розстановки. Клацніть на своє поле.", font=('Arial', 12))
        self.status_label.pack(pady=5)

        # Панель розстановки кораблів
        self.setup_panel = tk.Frame(self.root)
        self.setup_panel.pack(pady=10)

        self.setup_label = tk.Label(self.setup_panel, text=f"Розмістіть корабель ({self.ships_to_place[0]} кл.):",
                                    font=('Arial', 12, 'bold'))
        self.setup_label.pack(side=tk.LEFT, padx=10)

        self.btn_orient = tk.Button(self.setup_panel, text="Горизонтально (вправо)", command=self.toggle_orientation,
                                    bg="#e0e0e0")
        self.btn_orient.pack(side=tk.LEFT)

    def create_grid(self, parent, is_player):
        letters = ["А", "Б", "В", "Г", "Д", "Е", "Ж", "З", "И", "К"]

        # Нумерація колонок
        for i, letter in enumerate(letters):
            tk.Label(parent, text=letter, font=('Arial', 10, 'bold')).grid(row=0, column=i + 1)
        # Нумерація рядків
        for i in range(1, 11):
            tk.Label(parent, text=str(i), font=('Arial', 10, 'bold'), width=2).grid(row=i, column=0)

        buttons = []
        for y in range(10):
            row_btns = []
            for x in range(10):
                btn = tk.Button(parent, width=3, height=1, bg="lightblue")
                if is_player:
                    btn.config(command=lambda r=y, c=x: self.place_player_ship(c, r))
                else:
                    btn.config(command=lambda r=y, c=x: self.player_shoot(c, r), state=tk.DISABLED)
                btn.grid(row=y + 1, column=x + 1, padx=1, pady=1)
                row_btns.append(btn)
            buttons.append(row_btns)
        return buttons

    def toggle_orientation(self):
        self.is_horizontal = not self.is_horizontal
        self.btn_orient.config(text="Горизонтально (вправо)" if self.is_horizontal else "Вертикально (вниз)")

    def place_player_ship(self, x, y):
        if not self.setup_phase: return

        size = self.ships_to_place[self.current_ship_index]
        coords = [(x + i, y) if self.is_horizontal else (x, y + i) for i in range(size)]

        if self.player_board.place_ship(coords):
            for cx, cy in coords:
                self.player_buttons[cy][cx].config(bg="gray")
            self.current_ship_index += 1

            if self.current_ship_index >= len(self.ships_to_place):
                self.setup_phase = False
                self.is_player_turn = True
                self.status_label.config(text="Бій почався! Стріляйте по полю ШІ.", fg="blue",
                                         font=('Arial', 14, 'bold'))
                self.setup_panel.pack_forget()  # Ховаємо панель налаштувань

                # Активуємо поле ШІ
                for row in self.ai_buttons:
                    for btn in row:
                        btn.config(state=tk.NORMAL)
            else:
                next_size = self.ships_to_place[self.current_ship_index]
                self.setup_label.config(text=f"Розмістіть корабель ({next_size} кл.):")
                self.status_label.config(text="Корабель встановлено.", fg="black")
        else:
            self.status_label.config(text="Помилка! Кораблі перетинаються, торкаються або виходять за межі.", fg="red")

    def player_shoot(self, x, y):
        if not self.is_player_turn: return
        btn = self.ai_buttons[y][x]
        if btn['state'] == tk.DISABLED: return

        result, coords, halo = self.ai_board.receive_shot(x, y)
        btn.config(state=tk.DISABLED)

        if result == 'miss':
            btn.config(bg="white", text="•")
            self.is_player_turn = False
            self.status_label.config(text="Хід ШІ...", fg="red")
            self.root.after(400, self.ai_turn)
        else:
            btn.config(bg="orange", text="X")
            if result == 'sunk':
                # Фарбуємо корабель в червоний
                for cx, cy in coords:
                    self.ai_buttons[cy][cx].config(bg="red")
                # Автоматичне обведення промахами (ореол)
                for hx, hy in halo:
                    h_btn = self.ai_buttons[hy][hx]
                    if h_btn['state'] != tk.DISABLED:
                        h_btn.config(bg="white", state=tk.DISABLED, text="•")

            if self.ai_board.is_all_sunk():
                messagebox.showinfo("Перемога!", "Ви знищили всі кораблі ШІ!")
                self.root.destroy()
            else:
                self.status_label.config(text="Влучання! Ваш хід.", fg="green")

    def ai_turn(self):
        if self.is_player_turn: return

        x, y = self.ai.get_next_move()
        result, coords, halo = self.player_board.receive_shot(x, y)
        btn = self.player_buttons[y][x]

        if result == 'miss':
            btn.config(bg="white", text="•")
            self.ai.update_result(x, y, 'miss')
            self.is_player_turn = True
            self.status_label.config(text="Ваш хід!", fg="blue")
        else:
            btn.config(bg="orange", text="X")
            if result == 'sunk':
                for cx, cy in coords:
                    self.player_buttons[cy][cx].config(bg="red")
                self.ai.update_result(x, y, 'sunk')

                # Додаємо ореол в пам'ять ШІ, щоб він туди не стріляв, і малюємо на дошці
                for hx, hy in halo:
                    self.ai.hunted_cells.add((hx, hy))
                    h_btn = self.player_buttons[hy][hx]
                    h_btn.config(bg="white", text="•")
            else:
                self.ai.update_result(x, y, 'hit')

            if self.player_board.is_all_sunk():
                messagebox.showinfo("Поразка", "ШІ знищив всі ваші кораблі!")
                self.root.destroy()
            else:
                self.root.after(400, self.ai_turn)


if __name__ == "__main__":
    root = tk.Tk()
    app = BattleshipGUI(root)
    root.mainloop()