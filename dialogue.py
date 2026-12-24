"""Small offline character dialogue deck; no network or model."""
import random
LINES = {
    "ready": ("戳鱼干嘛呀～", "喂，鱼鱼在呢！", "哼，又被发现了", "想摸摸鲸尾呀？", "米饭呢？"),
    "focus": ("嘘，一起认真会儿", "不许偷偷摸鱼喔", "我帮你守着时间", "再坚持一下下", "哼，我也在努力"),
    "break": ("终于能摆摆尾巴啦", "休息，休息！", "要不要喝口水呀", "鱼鱼去散步啦", "先歇一小会儿"),
    "complete": ("这一轮奖励一碗饭！", "做到啦！嘿嘿", "鲸鱼尾巴给你点赞", "这轮我们赢啦！"),
}

class Dialogue:
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.decks = {}
        self.last = {}
    def next(self, phase):
        phase = phase if phase in LINES else "ready"
        deck = self.decks.get(phase)
        if not deck:
            deck = list(LINES[phase])
            self.rng.shuffle(deck)
            if len(deck) > 1 and deck[-1] == self.last.get(phase):
                deck[-1], deck[0] = deck[0], deck[-1]
            self.decks[phase] = deck
        line=deck.pop()
        self.last[phase]=line
        return line
