#!/usr/bin/env python3
"""Generate Edge TTS narration (.mp3) plus word-level active-highlight ASS karaoke subtitles."""

from __future__ import annotations

import argparse
import asyncio
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Word:
    text: str
    start: float
    end: float


def ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    centiseconds = round(seconds * 100)
    hours, rem = divmod(centiseconds, 360000)
    minutes, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def ass_escape(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def attach_punctuation(raw_text: str, timed_words: list[Word]) -> list[Word]:
    """Re-attach trailing punctuation from the source script onto Edge-TTS word tokens."""
    normalized = raw_text.replace("—", ", ").replace("–", ", ")
    tokens = re.findall(r"\S+", normalized)
    if not timed_words:
        return timed_words
    tok_idx = 0
    enriched: list[Word] = []
    for w in timed_words:
        clean_w = re.sub(r"[^\w']+", "", w.text).lower()
        chosen = w.text
        for look in range(tok_idx, min(len(tokens), tok_idx + 4)):
            clean_tok = re.sub(r"[^\w']+", "", tokens[look]).lower()
            if clean_w and clean_tok == clean_w:
                chosen = tokens[look]
                tok_idx = look + 1
                break
        enriched.append(Word(chosen, w.start, w.end))
    return enriched


def group_words(words: list[Word], max_words: int = 3, max_chars: int = 22) -> list[list[Word]]:
    groups: list[list[Word]] = []
    current: list[Word] = []
    chars = 0
    for word in words:
        add = len(word.text) + (1 if current else 0)
        hard_break = bool(current and re.search(r"[.!?;:—]$", current[-1].text))
        if current and (len(current) >= max_words or chars + add > max_chars or hard_break):
            groups.append(current)
            current, chars = [], 0
        current.append(word)
        chars += add
    if current:
        groups.append(current)
    return groups


def write_ass(words: list[Word], path: Path, hook_text: str | None = None) -> None:
    header = """[Script Info]
Title: In This Town Karaoke Captions
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Karaoke,Arial,82,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,9,4,2,80,140,480,1
Style: HookBanner,Arial,62,&H0000FFFF,&H0000FFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,8,3,8,90,90,220,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []
    for group in group_words(words):
        for index, active in enumerate(group):
            start = active.start
            if index + 1 < len(group):
                end = max(active.end, group[index + 1].start)
            else:
                end = max(active.end + 0.08, start + 0.14)
            styled = []
            for i, word in enumerate(group):
                color = r"{\c&H0000FFFF&}" if i == index else r"{\c&H00FFFFFF&}"
                styled.append(color + ass_escape(word.text))
            line = " ".join(styled)
            events.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Karaoke,,0,0,0,,{line}")
    if hook_text:
        # Append after word-level events so scripts indexing word Dialogue lines keep 1:1 alignment.
        events.append(f"Dialogue: 1,0:00:00.00,0:00:02.60,HookBanner,,0,0,0,,{ass_escape(hook_text.strip().upper())}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def fallback_words_from_sentences(sentences: list[tuple[str, float, float]]) -> list[Word]:
    out: list[Word] = []
    for sent_text, s_start, s_end in sentences:
        tokens = re.findall(r"\S+", sent_text)
        if not tokens:
            continue
        total_chars = max(1, sum(len(t) for t in tokens))
        cursor = s_start
        span = max(0.05, s_end - s_start)
        for tok in tokens:
            dur = span * (len(tok) / total_chars)
            out.append(Word(tok, cursor, cursor + dur))
            cursor += dur
    return out


async def generate(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    mp3_path: Path,
    ass_path: Path,
    hook_text: str | None = None,
) -> None:
    try:
        import edge_tts
    except ImportError as error:
        raise RuntimeError(
            "edge-tts is not installed. Run: .venv/bin/python -m pip install edge-tts"
        ) from error

    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words: list[Word] = []
    sentences: list[tuple[str, float, float]] = []

    with mp3_path.open("wb") as audio:
        async for chunk in communicate.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                audio.write(chunk["data"])
            elif ctype == "WordBoundary":
                start = chunk["offset"] / 10_000_000
                duration = chunk["duration"] / 10_000_000
                token = str(chunk.get("text", "")).strip()
                if token:
                    words.append(Word(token, start, start + duration))
            elif ctype == "SentenceBoundary":
                start = chunk["offset"] / 10_000_000
                duration = chunk["duration"] / 10_000_000
                sentences.append((str(chunk.get("text", "")).strip(), start, start + duration))

    if not words and sentences:
        words = fallback_words_from_sentences(sentences)
    if not words:
        raise RuntimeError("The speech service returned no word boundaries; captions were not generated.")

    words = attach_punctuation(text, words)
    # A fallback boundary may contain a short phrase instead of one token.
    # Expand it before validating source-word alignment.
    expanded: list[Word] = []
    for word in words:
        parts = word.text.split()
        if len(parts) == 1:
            expanded.append(word)
            continue
        span = max(0.04, (word.end - word.start) / len(parts))
        for index, part in enumerate(parts):
            start = word.start + index * span
            expanded.append(Word(part, start, min(word.end, start + span)))
    words = expanded
    # Edge-TTS can occasionally omit a short boundary token (for example a
    # leading "The") while still returning valid audio.  v2 storyboards need
    # one exact caption boundary per source word, so fall back to sentence
    # timing rather than letting the later cut-fitting stage misalign scenes.
    expected = re.findall(r"\S+", text.replace("—", ", ").replace("–", ", "))
    normalized = lambda value: re.sub(r"[^\w']+", "", value).lower()
    aligned = len(words) == len(expected) and all(
        normalized(a.text) == normalized(b) for a, b in zip(words, expected)
    )
    if not aligned and sentences:
        # Preserve the source text for each sentence; Edge-TTS sentence
        # boundaries are reliable even when one WordBoundary is missing.
        source_sentences = [line.strip() for line in text.splitlines() if line.strip()]
        if len(source_sentences) == len(sentences):
            fallback = fallback_words_from_sentences([
                (source, timing[1], timing[2])
                for source, timing in zip(source_sentences, sentences)
            ])
        else:
            fallback = fallback_words_from_sentences(sentences)
        if len(fallback) == len(expected):
            words = fallback
    if len(words) != len(expected):
        # Last-resort alignment for a single dropped WordBoundary: retain the
        # real timings and insert the missing source token into the adjacent
        # gap.  This is preferable to aborting an otherwise valid render.
        repaired: list[Word] = []
        actual_index = 0
        for expected_index, token in enumerate(expected):
            wanted = normalized(token)
            if actual_index < len(words) and normalized(words[actual_index].text) == wanted:
                repaired.append(words[actual_index])
                actual_index += 1
                continue
            if actual_index < len(words) and expected_index + 1 < len(expected):
                if normalized(words[actual_index].text) == normalized(expected[expected_index + 1]):
                    start = repaired[-1].end if repaired else max(0.0, words[actual_index].start - 0.12)
                    end = words[actual_index].start
                    repaired.append(Word(token, start, max(start + 0.04, end)))
                    continue
            if actual_index < len(words):
                repaired.append(words[actual_index])
                actual_index += 1
        words = repaired
    write_ass(words, ass_path, hook_text=hook_text)
    print(f"Generated {mp3_path} and {ass_path} ({len(words)} timed words, voice={voice}, rate={rate}, pitch={pitch}).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("script", nargs="?", type=Path, help="UTF-8 text file containing narration")
    parser.add_argument("--text", help="Inline narration text (alternative to script file)")
    parser.add_argument("--voice", default="en-US-GuyNeural", help="Edge TTS voice (default: en-US-GuyNeural)")
    parser.add_argument("--rate", default="+15%", help="Speaking rate adjustment (default: +15%%)")
    parser.add_argument("--pitch", default="+0Hz", help="Optional pitch adjustment (default: +0Hz)")
    parser.add_argument("--hook", default=None, help="Optional 2.6s top scroll-stopper banner text")
    parser.add_argument("--output", type=Path, default=Path("output/voiceover.mp3"))
    parser.add_argument("--captions", type=Path, default=Path("output/captions.ass"))
    args = parser.parse_args()

    if args.text:
        text = args.text.strip()
    elif args.script:
        text = args.script.read_text(encoding="utf-8").strip()
    else:
        parser.error("Provide either a script file path or --text")

    if not text:
        parser.error("Script narration text is empty")

    asyncio.run(generate(text, args.voice, args.rate, args.pitch, args.output, args.captions, hook_text=args.hook))


if __name__ == "__main__":
    main()
