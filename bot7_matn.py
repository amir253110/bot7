"""🔤 Bot 7 — Matn asboblari: Lotin↔Kirill, registr, statistika, Base64, raqam→so'z va boshqalar."""

from __future__ import annotations

import base64
import binascii
import re
from collections import Counter
from html import escape

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message

from common import main_entry, register_basics, reply_menu, setup_logging

log = setup_logging("matn")
router = Router()

BTN_L2C = "🔄 Lotin → Kirill"
BTN_C2L = "🔁 Kirill → Lotin"
BTN_CASE = "🔠 Registr"
BTN_STAT = "📊 Statistika"
BTN_REV = "🔃 Teskari"
BTN_B64 = "🧬 Base64"
BTN_NUM = "🔢 Raqam → so'z"
BTN_CLEAN = "🧹 Tozalash"
MENU = reply_menu([
    [BTN_L2C, BTN_C2L], [BTN_CASE, BTN_STAT], [BTN_REV, BTN_B64], [BTN_NUM, BTN_CLEAN],
], "Asbobni tanlang yoki matn yuboring...")

TOOLS = {
    BTN_L2C: ("l2c", "Lotin matnini yuboring — Kirillga o'giraman:"),
    BTN_C2L: ("c2l", "Кирилл матнини юборинг — Lotinga o'giraman:"),
    BTN_CASE: ("case", "Matn yuboring — 4 xil registrda qaytaraman:"),
    BTN_STAT: ("stat", "Matn yuboring — to'liq statistikasini ko'rsataman:"),
    BTN_REV: ("rev", "Matn yuboring — teskari qilib beraman:"),
    BTN_B64: ("b64", "Matn yuboring. Base64 bo'lsa — ochaman, oddiy matn bo'lsa — kodlayman:"),
    BTN_NUM: ("num", "Butun son yuboring (masalan: <code>1250</code>) — so'z bilan yozaman:"),
    BTN_CLEAN: ("clean", "Matn yuboring — ortiqcha bo'shliq va bo'sh qatorlarni tozalayman:"),
}


class TextState(StatesGroup):
    wait = State()


register_basics(
    router,
    title="🔤 <b>Matn asboblari</b>",
    body=(
        "8 ta foydali asbob:\n\n🔄 Lotin ↔ Kirill\n🔠 Registr\n📊 Statistika\n🔃 Teskari\n"
        "🧬 Base64\n🔢 Raqam → so'z\n🧹 Tozalash\n\n"
        "💡 Asbob tanlamasdan matn yuborsangiz, yozuvni o'zim aniqlab o'giraman."
    ),
    help_text="📚 Asbobni tanlang va matn yuboring. Asbobni almashtirish uchun boshqa tugmani bosing.",
    kb=MENU,
)

# ═════════════════ Lotin ↔ Kirill ═════════════════

APOS = "'‘’ʻʼ`´"
LAT2CYR = {
    "a": "а", "b": "б", "d": "д", "f": "ф", "g": "г", "h": "ҳ", "i": "и", "j": "ж", "k": "к",
    "l": "л", "m": "м", "n": "н", "o": "о", "p": "п", "q": "қ", "r": "р", "s": "с", "t": "т",
    "u": "у", "v": "в", "x": "х", "y": "й", "z": "з",
}
CYR2LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j", "з": "z",
    "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "ts", "ч": "ch", "ш": "sh",
    "щ": "shch", "ъ": "'", "ь": "", "ы": "i", "э": "e", "ю": "yu", "я": "ya", "ў": "o'",
    "қ": "q", "ғ": "g'", "ҳ": "h",
}
LAT_VOWELS = "aeiou"
CYR_VOWELS = "аеёиоуэюяўыъь"


def lat_to_cyr(text: str) -> str:
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        low = ch.lower()
        nxt = text[i + 1] if i + 1 < n else ""
        nl = nxt.lower()
        after = text[i + 2] if i + 2 < n else ""
        up = ch.isupper()

        def put(s: str) -> None:
            out.append(s.upper() if up else s)

        if low in ("o", "g") and nxt and nxt in APOS:
            put("ў" if low == "o" else "ғ")
            i += 2
        elif low == "s" and nl == "h":
            put("ш")
            i += 2
        elif low == "c" and nl == "h":
            put("ч")
            i += 2
        elif low == "y" and nl == "o" and after not in APOS:
            put("ё")
            i += 2
        elif low == "y" and nl in ("u", "a"):
            put("ю" if nl == "u" else "я")
            i += 2
        elif low == "y" and nl == "e":
            put("е")
            i += 2
        elif low == "e":
            prev = text[i - 1] if i > 0 else ""
            put("э" if (not prev.isalpha() or prev.lower() in LAT_VOWELS) else "е")
            i += 1
        elif low in LAT2CYR:
            put(LAT2CYR[low])
            i += 1
        elif ch in APOS and i > 0 and text[i - 1].isalpha():
            out.append("ъ")
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def cyr_to_lat(text: str) -> str:
    out: list[str] = []
    n = len(text)
    for i, ch in enumerate(text):
        low = ch.lower()
        if low not in CYR2LAT:
            out.append(ch)
            continue
        res = CYR2LAT[low]
        if low == "е":
            prev = text[i - 1].lower() if i > 0 else ""
            if not prev.isalpha() or prev in CYR_VOWELS:
                res = "ye"
        if ch.isupper() and res:
            if len(res) > 1:
                nxt = text[i + 1] if i + 1 < n else ""
                res = res.upper() if (nxt.isalpha() and nxt.isupper()) else res.capitalize()
            else:
                res = res.upper()
        out.append(res)
    return "".join(out)


def has_cyrillic(text: str) -> bool:
    return bool(re.search(r"[а-яёўқғҳА-ЯЁЎҚҒҲ]", text))


# ═════════════════ boshqa asboblar ═════════════════

ONES = ["", "bir", "ikki", "uch", "to'rt", "besh", "olti", "yetti", "sakkiz", "to'qqiz"]
TENS = ["", "o'n", "yigirma", "o'ttiz", "qirq", "ellik", "oltmish", "yetmish", "sakson", "to'qson"]
SCALES = [(10**12, "trillion"), (10**9, "milliard"), (10**6, "million"), (10**3, "ming")]


def _below_1000(n: int) -> str:
    parts: list[str] = []
    h, rest = divmod(n, 100)
    if h:
        parts += [ONES[h], "yuz"]
    t, o = divmod(rest, 10)
    if t:
        parts.append(TENS[t])
    if o:
        parts.append(ONES[o])
    return " ".join(parts)


def num_to_words(n: int) -> str:
    if n == 0:
        return "nol"
    neg = n < 0
    n = abs(n)
    parts: list[str] = []
    for value, name in SCALES:
        q, n = divmod(n, value)
        if q:
            parts.append(f"{_below_1000(q)} {name}")
    if n:
        parts.append(_below_1000(n))
    return ("minus " if neg else "") + " ".join(parts)


def title_case(text: str) -> str:
    return re.sub(r"\S+", lambda w: w.group(0)[:1].upper() + w.group(0)[1:].lower(), text)


def sentence_case(text: str) -> str:
    low = text.lower()
    return re.sub(r"(^\s*|[.!?]\s+)(\w)", lambda m: m.group(1) + m.group(2).upper(), low)


def text_stats(text: str) -> str:
    words = re.findall(r"[^\W\d_]+(?:['ʻ’-][^\W\d_]+)*", text, flags=re.UNICODE)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    freq = Counter(w.lower() for w in words if len(w) > 2).most_common(3)
    top = ", ".join(f"{escape(w)} ({c})" for w, c in freq) or "—"
    wc = len(words)
    no_space = len(re.sub(r"\s", "", text))
    return (
        "📊 <b>Matn statistikasi</b>\n\n"
        f"🔤 Belgilar: <b>{len(text)}</b> (bo'shliqsiz: {no_space})\n"
        f"📝 So'zlar: <b>{wc}</b> (noyob: {len(set(w.lower() for w in words))})\n"
        f"📄 Gaplar: <b>{len(sentences)}</b>\n↩️ Qatorlar: <b>{len(text.splitlines()) or 1}</b>\n"
        f"📖 O'qish vaqti: ~<b>{max(1, round(wc / 200 * 60)) if wc else 0}</b> soniya\n"
        f"🗣 Aytish vaqti: ~<b>{max(1, round(wc / 130 * 60)) if wc else 0}</b> soniya\n"
        f"🏆 Ko'p uchraydigan: {top}"
    )


def clean_text(text: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.splitlines()]
    out: list[str] = []
    for ln in lines:
        if ln == "" and (not out or out[-1] == ""):
            continue
        out.append(ln)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out)


def base64_auto(text: str) -> tuple[str, str]:
    compact = text.strip()
    if compact and len(compact) % 4 == 0 and re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", compact):
        try:
            return "🔓 Ochildi", base64.b64decode(compact, validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            pass
    return "🔒 Kodlandi", base64.b64encode(text.encode("utf-8")).decode("ascii")


def process(tool: str, text: str) -> tuple[str, str]:
    """(sarlavha, natija) — natija oddiy matn (escape qilinmagan)."""
    if tool == "l2c":
        return "🔄 Kirill", lat_to_cyr(text)
    if tool == "c2l":
        return "🔁 Lotin", cyr_to_lat(text)
    if tool == "rev":
        return "🔃 Teskari", text[::-1]
    if tool == "clean":
        return "🧹 Tozalangan matn", clean_text(text)
    if tool == "b64":
        return base64_auto(text)
    if tool == "case":
        return "🔠 Registrlar", (
            f"BOSH HARFLAR:\n{text.upper()}\n\nkichik harflar:\n{text.lower()}\n\n"
            f"Har Bir So'z:\n{title_case(text)}\n\nGap boshi:\n{sentence_case(text)}"
        )
    if tool == "num":
        digits = re.sub(r"[\s_]", "", text)
        if not re.fullmatch(r"-?\d+", digits):
            raise ValueError("Faqat butun son yozing. Masalan: 1250")
        if len(digits.lstrip("-")) > 15:
            raise ValueError("Son juda katta (maksimum 15 xonali).")
        return "🔢 So'z bilan", num_to_words(int(digits))
    raise ValueError("Noma'lum asbob")


async def reply_result(m: Message, title: str, result: str) -> None:
    if len(result) > 3500:
        await m.answer_document(BufferedInputFile(result.encode("utf-8"), "natija.txt"), caption=f"{title} (uzun natija fayl sifatida)")
        return
    await m.answer(f"<b>{title}</b>\n\n<code>{escape(result)}</code>" if result else f"<b>{title}</b>\n\n<i>(bo'sh natija)</i>")


# ═════════════════ handlerlar ═════════════════

@router.message(F.text.in_(set(TOOLS)))
async def choose_tool(m: Message, state: FSMContext) -> None:
    key, prompt = TOOLS[m.text or ""]
    await state.set_state(TextState.wait)
    await state.update_data(tool=key)
    await m.answer(f"{m.text}\n\n{prompt}")


@router.message(TextState.wait, F.text)
async def run_tool(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    tool = data.get("tool", "l2c")
    text = m.text or ""
    try:
        if tool == "stat":
            await m.answer(text_stats(text))
            return
        title, result = process(tool, text)
    except ValueError as e:
        await m.answer(f"❗ {escape(str(e))}")
        return
    await reply_result(m, title, result)


@router.message(F.text, StateFilter(None))
async def auto_mode(m: Message) -> None:
    text = m.text or ""
    if not text.strip() or text.startswith("/"):
        await m.answer("🤔 Asbobni tanlang yoki matn yuboring 👇", reply_markup=MENU)
        return
    if has_cyrillic(text):
        await reply_result(m, "🔁 Lotin (avtomatik)", cyr_to_lat(text))
    else:
        await reply_result(m, "🔄 Kirill (avtomatik)", lat_to_cyr(text))


if __name__ == "__main__":
    main_entry(router, "matn", [
        ("start", "Botni ishga tushirish"), ("menu", "Asosiy menyu"),
        ("help", "Yordam"), ("cancel", "Bekor qilish"),
    ])
