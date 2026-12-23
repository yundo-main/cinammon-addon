#!/usr/bin/env python3
"""Keep stray '200~' and '~' characters out of the shell prompt when pasting (~/.inputrc)."""

from __future__ import annotations

from pathlib import Path

INPUTRC = Path.home() / ".inputrc"
SYSTEM_INPUTRC = "/etc/inputrc"
BLOCK_BEGIN = "# >>> cinammon-addon paste fix >>>"
BLOCK_END = "# <<< cinammon-addon paste fix <<<"

# Readline drops the unknown part of these sequences but types the final "~".
# Binding them to an empty macro makes it ignore the whole sequence. Bracketed paste
# itself stays on, so pasted multi-line text still does not run by itself.
#
# Ctrl+V and Insert mean "take the next key literally" in bash. Pressing one of them
# before the real paste key turns the start-of-paste marker into visible "^[[200~" text.
IGNORED_SEQUENCES = (
    r"\C-v",
    r"\e[2~",  # Insert key
    r"\e[201~",  # leftover end-of-paste marker
    r"\e[29~",  # Menu key
    r"\e[2;2~",  # Shift+Insert
    r"\e[2;5~",  # Ctrl+Insert
    r"\e[2;6~",  # Ctrl+Shift+Insert
)


def _strip_block(text: str) -> str:
    kept: list[str] = []
    inside = False
    for line in text.splitlines(keepends=True):
        if line.strip() == BLOCK_BEGIN:
            inside = True
        elif line.strip() == BLOCK_END:
            inside = False
        elif not inside:
            kept.append(line)
    return "".join(kept)


def is_enabled(inputrc: Path = INPUTRC) -> bool:
    try:
        text = inputrc.read_text(encoding="utf-8")
    except OSError:
        return False
    if BLOCK_BEGIN not in text or BLOCK_END not in text:
        return False
    # A block written by an older version counts as off, so switching it on updates it.
    lines = text.splitlines()
    return all(f'"{seq}": ""' in lines for seq in IGNORED_SEQUENCES)


def set_enabled(enabled: bool, inputrc: Path = INPUTRC) -> tuple[bool, str]:
    """Add or remove the paste fix, leaving the user's own ~/.inputrc lines alone."""
    try:
        original = inputrc.read_text(encoding="utf-8") if inputrc.exists() else ""
        if original.count(BLOCK_BEGIN) != original.count(BLOCK_END):
            return False, f"{inputrc}의 애드온 설정 구간이 손상되어 변경하지 않았습니다."
        rest = _strip_block(original)
        if enabled:
            lines = [BLOCK_BEGIN]
            if not rest.strip():
                # A personal ~/.inputrc replaces /etc/inputrc, so pull the defaults in.
                lines.append(f"$include {SYSTEM_INPUTRC}")
            lines += [f'"{seq}": ""' for seq in IGNORED_SEQUENCES]
            lines.append(BLOCK_END)
            if rest and not rest.endswith("\n"):
                rest += "\n"
            inputrc.write_text(rest + "\n".join(lines) + "\n", encoding="utf-8")
            return True, "붙여넣기 특수문자(200~, ~) 방지를 켰습니다. 새로 여는 터미널부터 적용됩니다."
        if rest.strip():
            inputrc.write_text(rest, encoding="utf-8")
        elif original:
            inputrc.unlink()
        return True, "붙여넣기 특수문자(200~, ~) 방지를 껐습니다. 새로 여는 터미널부터 적용됩니다."
    except (OSError, UnicodeDecodeError) as exc:
        return False, f"{inputrc} 설정 실패: {exc}"
