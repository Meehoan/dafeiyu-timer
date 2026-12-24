"""Tk application shell coordinating the timer, pet artwork, and controls."""

import tkinter as tk
import winsound
import time
import json
from dialogue import Dialogue
from winshape import WindowShape

from controls import ControlCard, INK, SURFACE, format_time, rounded_rectangle
from pets import PET_ROOT, load_pet
from settings import focus_stats, load_settings, record_focus_completion, save_settings
from timer import PomodoroTimer


TRANSPARENT = "#010203"
WINDOW_WIDTH = 240
WINDOW_HEIGHT = 220


def color_key_image(root, path):
    # The Win32 color-keyed window needs opaque RGB pixels of EXACT key
    # color for its transparent areas. Composite the source RGBA on a
    # solid key-color photo before showing it on the canvas.
    source = tk.PhotoImage(master=root, file=str(path))
    width, height = source.width(), source.height()
    image = tk.PhotoImage(master=root, width=width, height=height)
    image.put(TRANSPARENT, to=(0, 0, width, height))
    root.tk.call(str(image), "copy", str(source), "-compositingrule", "overlay")
    # Exact non-transparent pixel runs for a native clip region.
    runs=[]
    for y in range(height):
        x=0
        while x<width:
            if source.transparency_get(x,y):
                x+=1; continue
            begin=x
            while x<width and not source.transparency_get(x,y): x+=1
            runs.append((begin,y,x,y+1))
    image.visible_runs=runs
    return image

def mirror_image(root, source):
    width, height = source.width(), source.height()
    image = tk.PhotoImage(master=root, width=width, height=height)
    root.tk.call(str(image), 'copy', str(source), '-subsample', -1, 1)
    image.visible_runs=[(width-x2,y1,width-x1,y2) for x1,y1,x2,y2 in source.visible_runs]
    return image


def clamp_position(x, y, width, height, screen_width, screen_height):
    return (
        min(max(0, x), max(0, screen_width - width)),
        min(max(0, y), max(0, screen_height - height)),
    )


def next_walk_x(x, direction, minimum, maximum, step):
    if x <= minimum and direction < 0:
        direction = 1
    elif x >= maximum and direction > 0:
        direction = -1
    return min(maximum, max(minimum, x + direction * step)), direction


class DorodoroApp:
    """Own the companion window and cancel all scheduled Tk work on close."""
    def __init__(self, root):
        self.root = root
        self.settings = load_settings()
        self.pet = load_pet(PET_ROOT, self.settings["pet"])
        self.timer = PomodoroTimer(
            self.settings["focus_minutes"], self.settings["break_minutes"]
        )
        self._closed = False
        self._dragged = False
        self._animation_after = None
        self._ui_after = None
        self._walk_after = None
        self._speech_after = None
        self._click_after = None
        self._base_speech = None
        self._click_text = None
        self._last_click_at = -float('inf')
        self._dialogue = Dialogue()
        self._reaction_after = None
        self._reaction_name = None
        self._reaction_index = 0
        self._next_reaction = 'happy'
        self._walking = False
        self._walk_direction = -1
        self._active_focus_minutes = None

        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.wm_attributes("-transparentcolor", TRANSPARENT)
        root.configure(bg=TRANSPARENT)
        root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")

        self.canvas = tk.Canvas(
            root,
            width=WINDOW_WIDTH,
            height=WINDOW_HEIGHT,
            bg=TRANSPARENT,
            highlightthickness=0,
        )
        self.canvas.pack()
        self.images = {
            state: [color_key_image(root, path) for path in animation["frames"]]
            for state, animation in self.pet["animations"].items()
        }

        self.walk_mirrored = [mirror_image(root, frame) for frame in self.images['walk']]
        self.reaction_images = {}
        if self.settings["pet"] == "dafeiyu":
            folder = PET_ROOT / "dafeiyu"
            manifest = json.loads((folder / "click-frames.json").read_text(encoding="utf-8"))
            for name in ("happy", "tickle"):
                names = manifest[name]
                if len(names) != 6 or any((folder / n).name != n for n in names):
                    raise ValueError("Invalid click animation")
                self.reaction_images[name] = [color_key_image(root, folder / n) for n in names]

        rounded_rectangle(
            self.canvas,
            67,
            5,
            173,
            43,
            19,
            fill=SURFACE,
            outline=INK,
            width=2,
            tags=("timer",),
        )
        self.timer_text = self.canvas.create_text(
            120,
            24,
            text=format_time(self.timer.remaining_seconds),
            fill=INK,
            font=("Segoe UI Variable Display", 20, "bold"),
            tags=("timer",),
        )
        self.speech_shape = rounded_rectangle(
            self.canvas,
            24,
            45,
            216,
            78,
            14,
            fill=SURFACE,
            outline=INK,
            width=2,
            state="hidden",
        )
        self.speech_text = self.canvas.create_text(
            120,
            61,
            fill=INK,
            font=("Segoe UI", 9, "bold"),
            state="hidden",
        )
        self.pet_item = self.canvas.create_image(*self.pet["anchor"], tags=("pet",))

        self._place_initially()
        self.card = ControlCard(
            root,
            self._primary_action,
            self._reset,
            self._toggle_mute,
            self.close,
            self._commit_durations,
            self._toggle_walk,
            self._skip_break,
        )
        self.card.set_muted(self.settings["muted"])
        self.card.set_walk(self.settings["walk_on_break"])
        self._update_stats()
        self._bind_pointer_events()
        self._shape = WindowShape(root, WINDOW_WIDTH, WINDOW_HEIGHT, self.pet["anchor"], self.pet["size"])
        self._speech_visible = False
        self._set_animation("idle")
        self._update_ui()

    def _work_area(self):
        # ponytail: primary monitor only; use MonitorFromWindow if multi-monitor placement matters.
        return 0, 0, self.root.winfo_screenwidth(), self.root.winfo_screenheight() - 48

    def _clamp_to_work_area(self, x, y):
        left, top, right, bottom = self._work_area()
        local_x, local_y = clamp_position(
            x - left,
            y - top,
            WINDOW_WIDTH,
            WINDOW_HEIGHT,
            right - left,
            bottom - top,
        )
        return local_x + left, local_y + top

    def _place_initially(self):
        left, top, right, bottom = self._work_area()
        x = self.settings["x"]
        y = self.settings["y"]
        if x is None:
            x = right - WINDOW_WIDTH - 20
        if y is None:
            y = bottom - WINDOW_HEIGHT - 12
        x, y = self._clamp_to_work_area(x, y)
        self.home_position = (x, y)
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{x}+{y}")

    def _bind_pointer_events(self):
        # Stable canvas bindings avoid a moving hit target on hover.
        self.canvas.bind("<ButtonPress-1>", self._press_pet)
        self.canvas.bind("<B1-Motion>", self._drag_pet)
        self.canvas.bind("<ButtonRelease-1>", self._release_pet)
        self.canvas.bind("<ButtonPress-3>", self._right_click_pet)
        self.root.bind("<Escape>", lambda _event: self._hide_card())

    def _press_pet(self, event):
        self._pointer_origin = (event.x_root, event.y_root)
        self._window_origin = (self.root.winfo_x(), self.root.winfo_y())
        self._dragged = False

    def _drag_pet(self, event):
        if not hasattr(self, '_pointer_origin'):
            return
        dx = event.x_root - self._pointer_origin[0]
        dy = event.y_root - self._pointer_origin[1]
        if abs(dx) > 4 or abs(dy) > 4:
            self._dragged = True
        if not self._dragged:
            return
        x, y = self._clamp_to_work_area(
            self._window_origin[0] + dx, self._window_origin[1] + dy
        )
        self.root.geometry(f"+{x}+{y}")
        if self.card.visible:
            self._place_card()

    def _release_pet(self, _event):
        if not hasattr(self, '_pointer_origin'):
            return
        del self._pointer_origin
        if not self._dragged:
            self._click_feedback()
            return
        self.home_position = (self.root.winfo_x(), self.root.winfo_y())
        self.settings["x"], self.settings["y"] = self.home_position
        self._save_settings()

    def _right_click_pet(self, _event):
        # Right button alone owns the control panel; press toggles before
        # the existing delayed focus-out dismissal can run.
        self._toggle_card()
        return "break"

    def _toggle_card(self):
        if not self.card.visible:
            self._show_card()
        else:
            self._hide_card()

    def _show_card(self):
        self._update_stats()
        self.card.show(self.timer.focus_minutes, self.timer.break_minutes)
        self._place_card()

    def _hide_card(self):
        self.card.hide()

    def _place_card(self):
        self.card.place(
            (self.root.winfo_x(), self.root.winfo_y(), WINDOW_WIDTH, WINDOW_HEIGHT),
            self._work_area(),
        )

    def _commit_durations(self, focus, rest):
        self.timer.configure(focus, rest)
        self.settings["focus_minutes"] = focus
        self.settings["break_minutes"] = rest
        self._save_settings()

    def _primary_action(self):
        if self.timer.phase == "ready":
            self._clear_click_feedback()
            self._clear_reaction()
            self.card.commit_durations()
            self._active_focus_minutes = self.timer.focus_minutes
            self.timer.start_focus()
            self._set_animation("focus")
            self._hide_card()
            self._announce('一起认真一会儿！', 1800)
        elif self.timer.paused:
            self.timer.resume()
            if self.timer.phase == "break":
                self._settle_break()
            else:
                self._set_animation("focus")
        else:
            self.timer.pause()
            self._set_animation("idle")
        self._update_primary_label()

    def _reset(self):
        self._clear_click_feedback()
        self._clear_reaction()
        self.timer.reset()
        self._active_focus_minutes = None
        self._return_home()
        self._set_animation("idle")
        self._hide_speech()
        self._update_ui_once()

    def _skip_break(self):
        if self.timer.phase != "break":
            return
        self._clear_click_feedback()
        self._clear_reaction()
        self.timer.skip_break()
        self._return_home()
        self._set_animation("idle")
        self._hide_speech()
        self._announce("准备专注了吗？")
        self._update_ui_once()

    def _toggle_mute(self):
        self.settings["muted"] = not self.settings["muted"]
        self.card.set_muted(self.settings["muted"])
        self._save_settings()

    def _toggle_walk(self):
        self.settings["walk_on_break"] = not self.settings["walk_on_break"]
        self.card.set_walk(self.settings["walk_on_break"])
        self._save_settings()
        # Apply immediately when a break is already underway.
        self._settle_break()

    def _save_settings(self):
        try:
            save_settings(self.settings)
        except OSError:
            self.card.show_error("设置保存失败")

    def _update_stats(self):
        self.card.set_stats(*focus_stats(self.settings))

    def _set_animation(self, name):
        if name == getattr(self, "animation", None) and self._animation_after:
            return
        if self._animation_after:
            self.root.after_cancel(self._animation_after)
        self.animation = name
        self.frame_index = 0
        self._animate()

    def _animate(self):
        if self._closed:
            return
        animation = self.pet["animations"][self.animation]
        images = self.images[self.animation]
        index = self.frame_index % len(images)
        self._render_frame(index)
        self.frame_index += 1
        self._animation_after = self.root.after(
            animation["durations_ms"][index], self._animate
        )

    def _render_frame(self, index):
        frames = self.walk_mirrored if self.animation == 'walk' and self._walk_direction > 0 else self.images[self.animation]
        frame = frames[index % len(frames)]
        self._base_frame = frame
        self._shown_index = index
        if self._reaction_name is None:
            self._display_frame(frame)

    def _display_frame(self, frame):
        self.canvas.itemconfigure(self.pet_item, image=frame)
        self._shown_frame = frame
        self._apply_shape()

    def _begin_reaction(self):
        # One six-frame one-shot. The ordinary timer and walk continue.
        # Completion celebration has priority over optional click animation.
        if self._reaction_name or not self.reaction_images or self.animation == "celebrate":
            return
        self._reaction_name = self._next_reaction
        self._next_reaction = "tickle" if self._next_reaction == "happy" else "happy"
        self._reaction_index = 0
        self._reaction_step()

    def _reaction_step(self):
        if self._closed or self._reaction_name is None:
            return
        frames = self.reaction_images[self._reaction_name]
        if self._reaction_index >= len(frames):
            self._clear_reaction()
            return
        self._display_frame(frames[self._reaction_index])
        self._reaction_index += 1
        self._reaction_after = self.root.after(100, self._reaction_step)

    def _clear_reaction(self):
        if self._reaction_after is not None:
            self.root.after_cancel(self._reaction_after)
            self._reaction_after = None
        self._reaction_name = None
        if getattr(self, "_base_frame", None) is not None:
            self._display_frame(self._base_frame)

    def _apply_shape(self):
        frame=getattr(self, '_shown_frame', None)
        if frame is not None:
            self._shape.apply(frame.visible_runs, self._speech_visible)

    def _update_primary_label(self):
        if self.timer.phase == "ready":
            text = "开始专注"
        elif self.timer.paused:
            text = "继续"
        else:
            text = "暂停"
        self.card.set_primary_label(text)

    def _update_ui_once(self):
        self.canvas.itemconfigure(
            self.timer_text, text=format_time(self.timer.remaining_seconds)
        )
        self._update_primary_label()
        if self.card.set_break_phase(self.timer.phase == "break") and self.card.visible:
            self._place_card()

    def _update_ui(self):
        if self._closed:
            return
        transition = self.timer.tick()
        self._update_ui_once()
        self._on_transition(transition)
        self._ui_after = self.root.after(100, self._update_ui)

    def _on_transition(self, event):
        if event == "break_started":
            record_focus_completion(self.settings, self._active_focus_minutes)
            self._active_focus_minutes = None
            self._save_settings()
            self._update_stats()
            self._clear_reaction()
            self._set_animation("celebrate")
            self._alert()
            self._clear_click_feedback()
            self._announce(self._dialogue.next("complete"))
            self.root.after(1650, self._settle_break)
        elif event == "ready":
            self._alert()
            self._return_home()
            self._set_animation("idle")
            self._announce("准备专注了吗？")

    def _alert(self):
        if self.settings["muted"]:
            return
        try:
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except RuntimeError:
            pass

    def _announce(self, text, duration_ms=4000):
        if self._speech_after:
            self.root.after_cancel(self._speech_after)
            self._speech_after = None
        self._base_speech = text
        self._render_speech()
        if duration_ms is not None:
            self._speech_after = self.root.after(duration_ms, self._hide_speech)

    def _hide_speech(self):
        if self._speech_after:
            self.root.after_cancel(self._speech_after)
        self._base_speech = None
        self._speech_after = None
        self._render_speech()

    def _click_feedback(self):
        # Throttle only transient left-button feedback.
        now = time.monotonic()
        if now - self._last_click_at < 0.65:
            return
        self._last_click_at = now
        if self._click_after:
            self.root.after_cancel(self._click_after)
        self._click_text = self._dialogue.next(self.timer.phase)
        self._begin_reaction()
        self._render_speech()
        self._click_after = self.root.after(1800, self._clear_click_feedback)

    def _clear_click_feedback(self):
        if self._click_after:
            self.root.after_cancel(self._click_after)
            self._click_after = None
        self._click_text = None
        self._render_speech()

    def _render_speech(self):
        text = self._click_text or self._base_speech
        self._speech_visible = bool(text)
        self._apply_shape()
        state = "normal" if text else "hidden"
        self.canvas.itemconfigure(self.speech_shape, state=state)
        self.canvas.itemconfigure(self.speech_text, text=text or "", state=state)
        if text:
            self.canvas.tag_raise(self.speech_shape)
            self.canvas.tag_raise(self.speech_text)

    def _settle_break(self):
        """Start the configured break style once the celebration settles."""
        if self.timer.phase != "break" or self.timer.paused or self._closed:
            return
        if self.settings["walk_on_break"]:
            self._start_walking()
        else:
            self._cancel_walk()
            self._set_animation("idle")
            self._announce("休息时间", duration_ms=None)

    def _start_walking(self):
        if self.timer.phase != "break" or self.timer.paused or self._closed:
            return
        self._walking = True
        self._set_animation("walk")
        if self._walk_after:
            self.root.after_cancel(self._walk_after)
        self._step_walk()

    def _cancel_walk(self):
        self._walking = False
        if self._walk_after:
            self.root.after_cancel(self._walk_after)
            self._walk_after = None

    def _step_walk(self):
        if self._closed or self.timer.phase != "break" or self.timer.paused:
            self._cancel_walk()
            return
        left, _top, right, bottom = self._work_area()
        previous_direction = self._walk_direction
        x, self._walk_direction = next_walk_x(
            self.root.winfo_x(), self._walk_direction, left, right - WINDOW_WIDTH, 4
        )
        if self._walk_direction != previous_direction and self.animation == 'walk':
            self._render_frame(self._shown_index)
        self.root.geometry(f"+{x}+{bottom - WINDOW_HEIGHT}")
        if self.card.visible:
            self._place_card()
        self._walk_after = self.root.after(30, self._step_walk)

    def _return_home(self):
        self._cancel_walk()
        x, y = self._clamp_to_work_area(*self.home_position)
        self.root.geometry(f"+{x}+{y}")
        if self.card.visible:
            self._place_card()

    def close(self):
        if self._closed:
            return
        self._closed = True
        if not self._walking:
            self.settings["x"] = self.root.winfo_x()
            self.settings["y"] = self.root.winfo_y()
        self._save_settings()
        for callback in (
            self._animation_after,
            self._ui_after,
            self._walk_after,
            self._speech_after,
            self._click_after,
            self._reaction_after,
        ):
            if callback:
                try:
                    self.root.after_cancel(callback)
                except tk.TclError:
                    pass
        self.card.destroy()
        self.root.destroy()
