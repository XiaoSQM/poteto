"""Read explicitly supplied local Word text in memory. Never open Word or follow links."""
import argparse
from collections import Counter
import hashlib
from io import BytesIO
from pathlib import Path
import re
from struct import unpack_from
import xml.etree.ElementTree as ET
import zipfile


MAX_BYTES = 32 * 1024 * 1024
STATUS = ("OK", "PARTIAL", "ERROR")
KINDS = {"comments": "批注", "document": "正文", "footnotes": "脚注",
         "endnotes": "尾注", "header": "页眉", "footer": "页脚"}
WORD_NS = ("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}",
           "{http://purl.oclc.org/ooxml/wordprocessingml/main}")


class Unsupported(Exception):
    """Only our own messages are safe to display, never raw parser exceptions."""


class Report:
    def __init__(self):
        self.rows = []
        self.counts = Counter()
        self.gaps = set()

    def add(self, kind, index, text):
        text = " ".join(re.sub(r"[\x00-\x08\x0e-\x1f\x7f]", "", text).split())
        if text:
            self.rows.append((f"[{kind}#{index}]", text))
            self.counts[kind] += 1
        elif kind == "批注":
            self.gaps.add("存在无可读文字的批注")

    def show(self, start, limit):
        total = sum(len(text) for _, text in self.rows)
        if not total:
            raise Unsupported("没有可读取的文字")
        if not 1 <= start <= total or limit < 1:
            raise Unsupported("显示窗口超出文字范围，--start 和 --limit 须为正整数")
        end = min(total, start + limit - 1)
        comments, body = self.counts["批注"], self.counts["正文"]
        print(f"批注={comments} 正文={body} 附注等={len(self.rows) - comments - body} "
              f"文字={start}-{end}/{total}")
        offset = 0
        for label, text in self.rows:
            if offset >= end:
                break
            if offset + len(text) >= start:
                print(label, text[max(0, start - 1 - offset):end - offset])
            offset += len(text)
        if end < total:
            print(f"本文件续读参数 --start {end + 1} --limit {limit}")
        if start > 1 or end < total:
            self.gaps.add(f"只显示部分文字。一次展示全部可用 --start 1 --limit {total}")
        if self.gaps:
            print("未完整读取，" + "，".join(sorted(self.gaps)))
        return int(bool(self.gaps))


def paragraphs(root, w):
    """Keep empty paragraph numbers and cells. Read only text runs, never attributes."""
    parts = None
    for node in root.iter():
        if node.tag == w + "p":
            if parts is not None:
                yield "".join(parts)
            parts = []
        elif parts is not None and node.tag == w + "t":
            parts.append(node.text or "")
        elif parts is not None and node.tag in (w + "tab", w + "br", w + "cr"):
            parts.append(" ")
    if parts is not None:
        yield "".join(parts)


def read_xml(archive, name, kind):
    xml = archive.read(name)
    if b"<!DOCTYPE" in xml.replace(b"\0", b""):
        raise Unsupported("不读取含 DTD 的 XML")
    root = ET.fromstring(xml)
    if kind == "rels":
        return root, ""
    tag = {"header": "hdr", "footer": "ftr"}.get(kind, kind)
    for w in WORD_NS:
        if root.tag == w + tag:
            return root, w
    raise Unsupported("文档 XML 类型不匹配")


def docx_parts(archive):
    names = archive.namelist()
    if "word/document.xml" not in names or len(names) != len(set(names)):
        raise Unsupported("缺少 DOCX 主文档或存在重名部件")
    parts = {}
    for name in names:
        match = re.fullmatch(r"word/(document|comments|footnotes|endnotes|header\d*|footer\d*)\.xml", name)
        if match:
            parts[name] = match[1].rstrip("0123456789")
    rels = "word/_rels/document.xml.rels"
    if rels in names:
        parts[rels] = "rels"
    if sum(archive.getinfo(name).file_size for name in parts) > MAX_BYTES:
        raise Unsupported("解压后的文字部件超过 32 MiB")
    return parts


def read_docx(data, report):
    refs = {"comment": set(), "footnote": set(), "endnote": set()}
    found = {key: set() for key in refs}
    linked, required = set(), set()
    with zipfile.ZipFile(BytesIO(data)) as archive:
        parts = docx_parts(archive)
        for name in sorted(parts, key=lambda key: (parts[key] != "comments", key)):
            kind = parts[name]
            try:
                root, w = read_xml(archive, name, kind)
            except (ET.ParseError, zipfile.BadZipFile, Unsupported, RuntimeError, LookupError):
                if kind == "document":
                    raise Unsupported("主文档 XML 无效、加密或不支持")
                report.gaps.add(KINDS.get(kind, "关联") + "部件无法读取")
                continue
            if kind == "rels":
                for rel in root:
                    role = rel.get("Type", "").rsplit("/", 1)[-1]
                    target = rel.get("Target", "")
                    part = target[1:] if target.startswith("/") else "word/" + target
                    if role in KINDS and (parts.get(part) != role or rel.get("TargetMode") == "External"):
                        report.gaps.add(KINDS[role] + "关联部件缺失或不支持")
                    elif role in ("header", "footer") and rel.get("Id"):
                        linked.add((role, rel.get("Id")))
                continue
            for change in ("moveFrom", "moveTo", "ins", "del"):
                for mark in list(root.iter(w + change)):
                    report.gaps.add("存在文字修订，已略过删除和移出的内容")
                    if change in ("moveFrom", "del"):
                        mark.clear()
            for key in refs:
                refs[key].update(n.get(w + "id") for n in root.iter(w + key + "Reference"))
                found[key].update(n.get(w + "id") for n in root.iter(w + key))
            for key in ("commentRangeStart", "commentRangeEnd"):
                refs["comment"].update(n.get(w + "id") for n in root.iter(w + key))
            for key in ("header", "footer"):
                for n in root.iter(w + key + "Reference"):
                    required.add((key, next((v for k, v in n.items() if k.endswith("}id")), None)))
            if root.find(".//" + w + "altChunk") is not None:
                report.gaps.add("未展开 altChunk")
            if kind == "comments":
                for i, comment in enumerate(root.findall(w + "comment"), 1):
                    report.add("批注", i, " ".join(paragraphs(comment, w)))
            else:
                if kind == "document":
                    root = root.find(w + "body")
                    if root is None:
                        raise Unsupported("未找到正文部件")
                label = KINDS[kind] + re.sub(r"\D", "", name)
                for i, text in enumerate(paragraphs(root, w), 1):
                    report.add(label, i, text)
    for key in refs:
        if refs[key] - found[key]:
            report.gaps.add(KINDS[key + "s"] + "引用缺少对应文字")
    for role, _ in required - linked:
        report.gaps.add(KINDS[role] + "引用未关联")


# MS-DOC §2.9.73. Only the listed compressed bytes differ from Latin-1.
COMPRESSED = {b: bytes([b]).decode("cp1252") for b in
              (*range(0x82, 0x8D), *range(0x91, 0x9D), 0x9F)}


def pieces(word, clx, expected):
    """MS-DOC §2.4.1. Keep CP coordinates in UTF-16 units until every slice is known."""
    pos = 0
    while clx[pos:pos + 1] == b"\x01":  # Optional Prc records.
        pos += 3 + unpack_from("<H", clx, pos + 1)[0]
    if clx[pos:pos + 1] != b"\x02":
        raise Unsupported("找不到文字分段表")
    size = unpack_from("<I", clx, pos + 1)[0]
    count, residue = divmod(size - 4, 12)  # n+1 CPs followed by n PCDs.
    if size != len(clx) - pos - 5 or count < 1 or residue or expected * 2 > MAX_BYTES:
        raise Unsupported("文字分段表长度无效或文字过大")
    pos += 5
    out = bytearray()
    for i in range(count):
        lo, hi = unpack_from("<II", clx, pos + i * 4)
        fc = unpack_from("<I", clx, pos + (count + 1) * 4 + i * 8 + 2)[0]
        compressed = bool(fc & 0x40000000)
        start = (fc & 0x3fffffff) // (2 if compressed else 1)
        end = start + (hi - lo) * (1 if compressed else 2)
        if lo * 2 != len(out) or not lo < hi <= expected or end > len(word):
            raise Unsupported("文字分段位置无效或内容不全")
        chunk = word[start:end]
        if compressed:
            chunk = chunk.decode("latin1").translate(COMPRESSED).encode("utf-16le")
        out.extend(chunk)
    if len(out) != 2 * expected:
        raise Unsupported("文档声明长度与文字分段不符")
    return out


def field_results(raw):
    """Display only cached field results, including nested TOC fields. Never evaluate."""
    stack, output, visible = [], [], True
    for part in re.split(r"([\x13-\x15])", raw.decode("utf-16le")):
        if part == "\x13":
            stack.append(visible)
            visible = False
        elif part == "\x14":
            visible = stack[-1]
        elif part == "\x15":
            visible = stack.pop()
        elif visible:
            output.append(part)
    if stack:
        raise Unsupported("文档域未闭合")
    return "".join(output)


def read_doc(data, report):
    try:
        import olefile
    except ImportError:
        raise Unsupported("读取旧版 .doc 需要 Python 的 olefile 包")
    with olefile.OleFileIO(BytesIO(data)) as ole:
        word = ole.openstream("WordDocument").read()
        magic, version, flags = unpack_from("<HH6xH", word)
        if magic != 0xA5EC or version not in (0xC1, 0xD9, 0x101, 0x10C, 0x112) or flags & 0x8100:
            raise Unsupported("旧版文档加密或版本不支持")
        csw, cslw, pairs = unpack_from("<H28xH88xH", word, 32)
        if (csw, cslw) != (14, 22) or pairs < 34:
            raise Unsupported("文档信息块结构不支持")
        table = ole.openstream("1Table" if flags & 0x200 else "0Table").read()

    def block(index):
        # MS-DOC §2.5.6, zero-based fc/lcb pairs in FibRgFcLcb97.
        pos, size = unpack_from("<II", word, 154 + 8 * index)
        if size and pos + size > len(table):
            raise Unsupported("文档索引表越界")
        return table[pos:pos + size]

    body, ftn, hdr, _, atn, edn, tb, htb = unpack_from("<8I", word, 76)
    sizes = (body, ftn, hdr, atn, edn, tb, htb)
    text = pieces(word, block(33), sum(sizes) + int(any(sizes[1:])))
    refs, ranges = block(4), block(5)
    if atn or refs or ranges:
        # PlcfandTxt's penultimate CP ends the last comment. Its last CP is undefined.
        n = len(ranges) // 4 - 2
        base = body + ftn + hdr
        if n < 1 or len(ranges) % 4 or len(refs) != n * 34 + 4:
            raise Unsupported("批注索引数量不一致")
        for i in range(n):
            anchor = unpack_from("<I", refs, 4 * i)[0]
            lo, hi = unpack_from("<II", ranges, 4 * i)
            if anchor >= body or text[anchor*2:anchor*2+2] != b"\x05\0":
                report.gaps.add("部分批注缺少正文锚点")
            if not 0 <= lo < hi < atn or (i == 0 and lo) or (i == n - 1 and hi != atn - 1):
                raise Unsupported("批注文字范围无效")
            comment = field_results(text[(base + lo)*2:(base + hi)*2])
            report.add("批注", i + 1, comment)

    pos = 0
    for label, size in zip(("正文", "脚注", "页眉页脚", "批注", "尾注", "文本框", "页眉文本框"), sizes):
        if size and label != "批注":
            content = field_results(text[pos*2:(pos + size)*2])
            for i, line in enumerate(re.split(r"[\r\x07]", content), 1):
                report.add(label, i, line)
        pos += size


def inspect(path, start, limit):
    digest, status = "-", 2
    report = Report()
    try:
        reader = {".doc": read_doc, ".docx": read_docx}.get(path.suffix.lower())
        if not reader or str(path).replace("\\", "/").startswith("//"):
            raise Unsupported("只接受本地 .doc 或 .docx 文件")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise Unsupported("文件超过 32 MiB 安全读取上限")
        digest = hashlib.sha256(data).hexdigest()
        reader(data, report)
        status = report.show(start, limit)
    except Unsupported as exc:
        print("无法读取，" + str(exc))
    except FileNotFoundError:
        print("找不到指定文件或所需文档流")
    except Exception:
        print("无法读取，请检查文件权限、加密、格式或结构损坏")
    print(f"POTETO_DOC status={STATUS[status]} sha256={digest} comments={report.counts['批注']}")
    return status


def main():
    parser = argparse.ArgumentParser(description="只读检查本地要求说明或模板中的结构化文字")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--start", type=int, default=1, help="每个文件的起始字符，从 1 开始")
    parser.add_argument("--limit", type=int, default=12000, help="每个文件显示的规范化字符数，默认 12000")
    args = parser.parse_args()
    print("只读提取批注、正文及附注等文字，未核验版式、图像、公式、修订或嵌入对象。")
    status = 0
    for i, path in enumerate(args.files, 1):
        print(f"[文件#{i}]", " ".join(path.name.split()))
        status = max(status, inspect(path, args.start, args.limit))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
