// Reads the first sheet of an .xlsx file, with no library.
// Gives the same cells as the Python app (which uses openpyxl).
//
// An .xlsx file is a zip of XML files. The browser can unpack one itself
// ("DecompressionStream"), and only a little XML needs to be understood:
// which sheet is first, the shared text, which styles are dates, and the cells.
//
// A cell comes back as: a number, a text, true or false, null (empty),
// { day: "2026-01-05", at: ... } for a date, or { time: ... } for a time or a
// length of time, which is neither a date nor a number. "at" and "time" keep
// the exact moment, so that two sales at different times are not one copy.

(function (lab) {
  "use strict";

  // ------------------------------------------------------------- the zip

  // name -> a function that unpacks that file as text.
  function unzip(bytes) {
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const u16 = (at) => view.getUint16(at, true);
    const u32 = (at) => view.getUint32(at, true);

    // The list of files is at the end. Look backwards for where it starts.
    let end = bytes.length - 22;
    while (end >= 0 && u32(end) !== 0x06054b50) end--;
    if (end < 0) throw new Error("not a zip file");

    const files = new Map();
    let at = u32(end + 16);
    for (let n = u16(end + 10); n > 0; n--) {
      if (u32(at) !== 0x02014b50) throw new Error("damaged zip file");
      const method = u16(at + 10), size = u32(at + 20), local = u32(at + 42);
      const name_length = u16(at + 28);
      const name = new TextDecoder().decode(bytes.subarray(at + 46, at + 46 + name_length));
      at += 46 + name_length + u16(at + 30) + u16(at + 32);
      files.set(name, async () => {
        const start = local + 30 + u16(local + 26) + u16(local + 28);
        let data = bytes.subarray(start, start + size);
        if (method === 8) {
          const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"));
          data = new Uint8Array(await new Response(stream).arrayBuffer());
        } else if (method !== 0) throw new Error("unknown kind of zip");
        return new TextDecoder("utf-8", { fatal: true }).decode(data);
      });
    }
    return files;
  }

  // ------------------------------------------------------------- the XML

  const ENTITIES = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'" };
  const unescape = (text) =>
    text.replace(/&(#x?[0-9a-fA-F]+|\w+);/g, (whole, code) => {
      if (code[0] !== "#") return ENTITIES[code] ?? whole;
      return String.fromCodePoint(code[1] === "x" ? parseInt(code.slice(2), 16) : +code.slice(1));
    });

  // A small tree of { tag, attributes, children, text }. Prefixes such as
  // "x:" are dropped, as they only name the dictionary the tag comes from.
  function parse_xml(source) {
    const root = { tag: "", attributes: {}, children: [], text: "" };
    const open = [root];
    const pieces = /<!\[CDATA\[([\s\S]*?)\]\]>|<!--[\s\S]*?-->|<[?!][^>]*>|<\/[^>]*>|<((?:[^<>"']|"[^"]*"|'[^']*')+)>|([^<]+)/g;
    for (const [whole, cdata, tag, text] of source.matchAll(pieces)) {
      const here = open[open.length - 1];
      if (cdata !== undefined) here.text += cdata;
      else if (text !== undefined) here.text += unescape(text);
      else if (tag !== undefined) {
        const name = tag.match(/^[^\s/]+/)[0];
        const node = { tag: name.slice(name.indexOf(":") + 1), attributes: {}, children: [], text: "" };
        for (const [, key, double, single] of tag.matchAll(/([^\s=/]+)\s*=\s*(?:"([^"]*)"|'([^']*)')/g)) {
          node.attributes[key] = unescape(double ?? single);
        }
        here.children.push(node);
        if (!tag.endsWith("/")) open.push(node);
      } else if (whole.startsWith("</")) open.pop();
    }
    if (open.length !== 1 || !root.children.length) throw new Error("damaged XML");
    return root.children[0];
  }

  const child = (node, tag) => node?.children.find((c) => c.tag === tag);
  const children = (node, tag) => (node ? node.children.filter((c) => c.tag === tag) : []);

  // Text in a cell or in the shared list: plain, or in differently styled runs.
  const rich_text = (node) =>
    [...children(node, "t"), ...children(node, "r").flatMap((r) => children(r, "t"))]
      .map((t) => t.text)
      .join("");

  // ------------------------------------------------------------- dates

  // Excel's built-in date and time formats. The rest are written in the file.
  const BUILT_IN = {
    14: "mm-dd-yy", 15: "d-mmm-yy", 16: "d-mmm", 17: "mmm-yy", 18: "h:mm AM/PM",
    19: "h:mm:ss AM/PM", 20: "h:mm", 21: "h:mm:ss", 22: "m/d/yy h:mm",
    45: "mm:ss", 46: "[h]:mm:ss", 47: "mmss.0",
  };

  // "date", "length" (of time, such as [h]:mm) or "" (an ordinary number).
  function format_kind(format) {
    const first = String(format ?? "").split(";")[0];
    const plain = first.replace(/".*?"|\[(?!hh?\]|mm?\]|ss?\])[^\]]*\]/g, "");
    if (!/(?<![_\\])[dmhysDMHYS]/.test(plain)) return "";
    return /\[hh?\](:mm(:ss(\.0*)?)?)?|\[mm?\](:ss(\.0*)?)?|\[ss?\](\.0*)?/i.test(first) ? "length" : "date";
  }

  const DAY = 86400000;

  // Excel counts days from 30 December 1899 (or from 1904 on some files).
  function from_serial(value, from_1904) {
    let day = Math.floor(value);
    const part = Math.round((value - day) * DAY);
    if (value >= 0 && value < 1 && part < DAY) return { time: value };
    if (value > 0 && value < 60 && !from_1904) day += 1; // Excel's 1900 mistake
    const epoch = from_1904 ? Date.UTC(1904, 0, 1) : Date.UTC(1899, 11, 30);
    const moment = new Date(epoch + day * DAY + part);
    const year = moment.getUTCFullYear();
    if (!(year >= 1 && year <= 9999)) return "#VALUE!";
    return { day: moment.toISOString().slice(0, 10), at: part };
  }

  // ------------------------------------------------------------- the sheet

  function number(text) {
    const plain = text.trim();
    if (!/^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/.test(plain)) throw new Error("not a number");
    return Number(plain);
  }

  function read_cell(cell, book) {
    const type = cell.attributes.t ?? "n";
    if (type === "inlineStr") {
      const inline = child(cell, "is");
      return inline ? rich_text(inline) : null;
    }
    const text = child(cell, "v")?.text || null;
    if (text === null) return null;
    if (type === "n") {
      const value = number(text);
      const kind = book.styles[+(cell.attributes.s ?? 0)];
      if (kind === "length") return { time: value };
      return kind === "date" ? from_serial(value, book.from_1904) : value;
    }
    if (type === "s") {
      const found = book.shared[number(text)];
      if (found === undefined) throw new Error("missing text");
      return found;
    }
    if (type === "b") return number(text) !== 0;
    if (type === "d") {
      const day = text.match(/^\d{4}-\d{2}-\d{2}/);
      return day ? { day: day[0], at: text.slice(10) } : { time: text };
    }
    return text; // "str" (a formula's text) and "e" (such as #DIV/0!)
  }

  // "C7" -> 2
  function column_of(position) {
    let column = 0;
    for (const letter of position.match(/^[A-Z]+/)[0]) column = column * 26 + letter.charCodeAt(0) - 64;
    return column - 1;
  }

  // The rows of the first sheet, each a list of cells.
  async function xlsx_table(bytes) {
    const files = unzip(bytes);
    const xml = async (name) => (files.has(name) ? parse_xml(await files.get(name)()) : null);

    const workbook = await xml("xl/workbook.xml");
    const links = new Map(
      children(await xml("xl/_rels/workbook.xml.rels"), "Relationship").map((r) => {
        const target = r.attributes.Target;
        const path = target.startsWith("/") ? target.slice(1) : "xl/" + target;
        return [r.attributes.Id, { path, type: r.attributes.Type }];
      }),
    );
    // Chart pages are listed among the sheets but hold no cells.
    const first = children(child(workbook, "sheets"), "sheet")
      .map((sheet) => links.get(Object.entries(sheet.attributes).find(([key]) => key.endsWith(":id"))?.[1]))
      .find((link) => link && link.type.endsWith("/worksheet"));

    const styles = await xml("xl/styles.xml");
    const formats = new Map(
      children(child(styles, "numFmts"), "numFmt").map((f) => [+f.attributes.numFmtId, f.attributes.formatCode]),
    );
    const book = {
      from_1904: ["1", "true"].includes(child(workbook, "workbookPr")?.attributes.date1904),
      shared: children(await xml("xl/sharedStrings.xml"), "si").map(rich_text),
      styles: children(child(styles, "cellXfs"), "xf").map((xf) => {
        const id = +(xf.attributes.numFmtId ?? 0);
        return format_kind(formats.get(id) ?? BUILT_IN[id]);
      }),
    };

    const sheet = await xml(first.path);
    return children(child(sheet, "sheetData"), "row").map((row) => {
      const cells = [];
      let column = -1;
      for (const cell of children(row, "c")) {
        column = cell.attributes.r ? column_of(cell.attributes.r) : column + 1;
        cells[column] = read_cell(cell, book);
      }
      return Array.from(cells, (value) => value ?? null); // no holes
    });
  }

  lab.xlsx_table = xlsx_table;
})((globalThis.DecisionLab = globalThis.DecisionLab || {}));
