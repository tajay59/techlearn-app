"""Small helpers that build TechLearn page-tree blocks in the shapes the
viewer reads (checked against pages saved by the builder, 2026-12-20).

Text fields: paragraph `text` and callout `body` are Markdown; table cells are
inline Markdown; procedure step `body` and quiz text are plain text.
An image's `asset_id` written as "@file.png" is replaced by the loader with
the id asset-svc gives that file, and an `href` written as "@@file.png" with
that file's /media/ address (the full-size view).
"""

from __future__ import annotations

import re
from pathlib import Path

FIRMWARE = Path(__file__).parent / "firmware"


class Page:
    """Collects blocks for one tutorial. Most ids are a running number, so they
    move when a block is added or removed. Readers' saved results belong to the
    ids of quizzes, procedures and their steps, so those come from their titles:
    keep a title unchanged once its tutorial is published."""

    def __init__(self, key: str):
        self.key = key
        self.n = 0
        self.blocks: list[dict] = []
        self.sections = 0

    def _id(self) -> str:
        self.n += 1
        return f"{self.key}-{self.n:03d}"

    def _named(self, kind: str, title: str) -> str:
        return f"{self.key}-{kind}-{_slug(title)}"[:64]

    def _block(
        self,
        type_: str,
        props: dict,
        h: int,
        children: list[dict] | None = None,
        id_: str | None = None,
    ) -> dict:
        return {
            "id": id_ or self._id(),
            "type": type_,
            "grid": {"x": 0, "y": 0, "w": 12, "h": h},
            "display_order": 0,
            "visible": True,
            "style": None,
            "props": props,
            "children": children or [],
        }

    def add(
        self,
        type_: str,
        props: dict,
        h: int = 3,
        children: list[dict] | None = None,
        id_: str | None = None,
    ) -> dict:
        b = self._block(type_, props, h, children, id_)
        self.blocks.append(b)
        return b

    # ── Block kinds ─────────────────────────────────────────────────────────
    def hero(self, title: str, subtitle: str):
        return self.add(
            "hero",
            {
                "title": title,
                "subtitle": subtitle,
                "subtitleVisible": True,
                "ctaVisible": False,
            },
            5,
        )

    def section(self, text: str):
        self.sections += 1
        return self.add(
            "section_heading",
            {"number": f"{self.sections:02d}", "text": text, "level": "h2"},
            2,
        )

    def heading(self, text: str, level: str = "h3"):
        return self.add(
            "heading", {"text": text, "level": level, "alignment": "left"}, 1
        )

    def p(self, text: str, h: int | None = None):
        text = _dedent(text)
        return self.add("paragraph", {"text": text}, h or max(2, len(text) // 260 + 1))

    def callout(self, variant: str, header: str, body: str, h: int = 3):
        # variants with their own colours: note, tip, warning, important
        return self.add(
            "callout", {"variant": variant, "header": header, "body": _dedent(body)}, h
        )

    def image(self, file: str, alt: str, caption: str, h: int = 8, width: str = "100%"):
        # asset_id is the name the builder writes and the reader reads. The
        # figure links to the full-size file so phone readers can zoom.
        return self.add(
            "image",
            {
                "asset_id": "@" + file,
                "href": "@@" + file,
                "alt": alt,
                "caption": caption,
                "fit": "contain",
                "width": width,
                "alignment": "center",
            },
            h,
        )

    def math(self, latex: str, caption: str = ""):
        return self.add(
            "math_equation",
            {"latex_source": latex, "display_mode": True, "caption": caption},
            2,
        )

    def code(
        self,
        code: str,
        filename: str = "",
        language: str = "c",
        h: int | None = None,
        line_numbers: bool = True,
    ):
        # An excerpt would number its lines from 1, so excerpts turn them off.
        code = code.strip("\n")
        return self.add(
            "code_block",
            {
                "language": language,
                "code": code,
                "filename": filename,
                "lineNumbers": line_numbers,
                "showCopy": True,
            },
            h or max(3, code.count("\n") // 2 + 2),
        )

    def firmware(self, name: str, h: int | None = None):
        return self.code(
            (FIRMWARE / name).read_text(encoding="utf-8"), filename=name, h=h
        )

    def table(
        self,
        header: list[str],
        rows: list[list[str]],
        caption: str = "",
        h: int | None = None,
        compact: bool = False,
    ):
        cols = [{"key": f"c{i}", "label": t} for i, t in enumerate(header)]
        data = [{f"c{i}": v for i, v in enumerate(r)} for r in rows]
        return self.add(
            "table",
            {
                "columns": cols,
                "rows": data,
                "caption": caption,
                "bordered": True,
                "striped": True,
                "compact": compact,
            },
            h or len(rows) + 2,
        )

    def bits(self, values: str, caption: str):
        """One byte as a table: columns 7 to 0, one row of bits. Eight compact
        columns fit a 375 px phone; a ninth label column doesn't, so the
        register's name goes in the caption."""
        return self.table(*_bits(values), caption=caption, h=3, compact=True)

    def procedure(self, title: str, steps: list[tuple], h: int | None = None):
        """steps: (title, body) or (title, body, callout_type, callout_text)."""
        out = []
        for s in steps:
            st = {
                "id": f"{self.key}-step-{_slug(s[0])}"[:64],
                "title": s[0],
                "body": _dedent(s[1]),
            }
            if len(s) > 2:
                st["callout_type"], st["callout_text"] = s[2], _dedent(s[3])
            out.append(st)
        assert len({st["id"] for st in out}) == len(out), (
            f"{self.key}: two steps share a title"
        )
        return self.add(
            "procedure",
            {
                "title": title,
                "steps": out,
                "numbered": True,
                "connector": True,
                "allow_check_off": True,
            },
            h or len(steps) * 2 + 1,
            id_=self._named("procedure", title),
        )

    def accordion(self, items: list[tuple[str, list[dict]]], h: int = 3):
        """items: (title, [child blocks made with .child_*])."""
        props_items, children = [], []
        for title, kids in items:
            props_items.append(
                {"id": self._id(), "title": title, "blockIds": [k["id"] for k in kids]}
            )
            children.extend(kids)
        return self.add(
            "accordion", {"items": props_items, "multiple": True}, h, children
        )

    def quiz(self, title: str, questions: list[dict]):
        """The viewer doesn't shuffle options, so "place": n moves the right
        answer to position n (the others keep their order) to vary where it sits."""
        qs = []
        for i, q in enumerate(questions):
            opts = list(q["options"])
            answer = q["answer"]
            if "place" in q:
                opts.insert(q["place"], opts.pop(answer))
                answer = q["place"]
            qs.append(
                {
                    "id": f"{self.key}-q{i + 1}",
                    "question_text": q["q"],
                    "type": "single",
                    "options": [
                        {
                            "id": f"{self.key}-q{i + 1}-{j}",
                            "text": t,
                            "correct": j == answer,
                        }
                        for j, t in enumerate(opts)
                    ],
                    "explanation": q.get("why", ""),
                }
            )
        return self.add(
            "quiz",
            {
                "title": title,
                "questions": qs,
                "pass_score": 70,
                "show_answers": True,
                "retry": True,
            },
            len(questions) * 3 + 2,
            id_=self._named("quiz", title),
        )

    # Children for accordions: built but not added to the page's top level.
    def child_p(self, text: str):
        return self._block("paragraph", {"text": _dedent(text)}, 3)

    def child_code(self, code: str, filename: str = ""):
        code = code.strip("\n")
        return self._block(
            "code_block",
            {
                "language": "c",
                "code": code,
                "filename": filename,
                "lineNumbers": True,
                "showCopy": True,
            },
            max(3, code.count("\n") // 2 + 2),
        )

    def child_firmware(self, name: str):
        return self.child_code(
            (FIRMWARE / name).read_text(encoding="utf-8"), filename=name
        )

    def child_table(
        self,
        header: list[str],
        rows: list[list[str]],
        caption: str = "",
        compact: bool = False,
    ):
        cols = [{"key": f"c{i}", "label": t} for i, t in enumerate(header)]
        data = [{f"c{i}": v for i, v in enumerate(r)} for r in rows]
        return self._block(
            "table",
            {
                "columns": cols,
                "rows": data,
                "caption": caption,
                "bordered": True,
                "compact": compact,
            },
            len(rows) + 2,
        )

    def child_bits(self, values: str, caption: str):
        return self.child_table(*_bits(values), caption=caption, compact=True)

    def tree(self) -> dict:
        y = 0
        for b in self.blocks:
            _keep_units(b)
        for i, b in enumerate(self.blocks):
            b["grid"]["y"] = y
            b["display_order"] = i
            y += b["grid"]["h"]
        # The builder's current schema (frontend utils/blockMigrations.ts); an
        # older number makes it re-run migrations that rebuild accordion items.
        # 760px keeps prose near 75 characters a line and still fits tables and code.
        return {
            "schema_version": "1.8",
            "canvas_max_width": "760px",
            "layout": self.blocks,
        }


# A number and its unit stay on one line ("5 V", "220 Ω", "250 ms").
_UNIT = re.compile(r"(?<=\d) (?=(?:kΩ|Ω|mA|ms|µs|MHz|kHz|Hz|mm|KB|V)(?![A-Za-z]))")


def _keep_units(block: dict) -> None:
    """Swap the space before a unit for a no-break space in a block's text,
    and in its children's; code is left exactly as written."""

    def walk(v):
        if isinstance(v, str):
            return _UNIT.sub("\u00a0", v)
        if isinstance(v, list):
            return [walk(x) for x in v]
        if isinstance(v, dict):
            return {k: walk(x) for k, x in v.items()}
        return v

    if block["type"] != "code_block":
        block["props"] = walk(block["props"])
    for child in block["children"]:
        _keep_units(child)


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _bits(values: str) -> tuple[list[str], list[list[str]]]:
    """'1111 0000' -> header 7..0 and one row of the eight bits."""
    v = values.replace(" ", "")
    assert len(v) == 8 and set(v) <= {"0", "1", "?"}, values
    return [str(b) for b in range(7, -1, -1)], [list(v)]


def _dedent(text: str) -> str:
    """Join a triple-quoted paragraph: keep blank lines and list lines, unwrap the rest."""
    lines = [ln.strip() for ln in text.strip("\n").splitlines()]
    out: list[str] = []
    for ln in lines:
        if not ln:
            out.append("")
        elif (
            out
            and out[-1]
            and not re.match(r"^([-*]|\d+\.|\|)\s", ln)
            and not out[-1].startswith("|")
        ):
            out[-1] += " " + ln
        else:
            out.append(ln)
    return "\n".join(out)
