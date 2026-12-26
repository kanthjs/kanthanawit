// Post-render: make every page lighter without changing how it looks.
//
// - MathJax loads only on pages that contain math. Quarto also adds it to pages
//   that merely list posts, and pairs it with a polyfill no current browser needs.
// - Images load when the reader scrolls near them, except the first one on the
//   page, which is likely visible at once.
// - PNGs get their height, so the text below does not jump when they arrive.

const out = Deno.env.get("QUARTO_PROJECT_OUTPUT_DIR") ?? "_site";

const MATH = /class="math[ "]/;
const POLYFILL = /[ \t]*<script src="[^"]*\/polyfill[^"]*"><\/script>\n?/g;
const MATHJAX = /[ \t]*<script[^>]* src="[^"]*mathjax[^"]*"[^>]*><\/script>\n?/g;

function* pages(dir: string): Generator<string> {
  for (const entry of Deno.readDirSync(dir)) {
    const path = `${dir}/${entry.name}`;
    if (entry.isDirectory) yield* pages(path);
    else if (entry.name.endsWith(".html")) yield path;
  }
}

/** Width and height from the PNG header, or undefined for anything else. */
function pngSize(path: string): [number, number] | undefined {
  try {
    using file = Deno.openSync(path);
    const head = new Uint8Array(24);
    if (file.readSync(head) !== 24 || head[0] !== 0x89 || head[1] !== 0x50) return;
    const view = new DataView(head.buffer);
    return [view.getUint32(16), view.getUint32(20)];
  } catch {
    return;
  }
}

function slimImage(tag: string, page: string, first: boolean): string {
  let add = "";
  if (!first && !tag.includes("loading=")) add += ` loading="lazy" decoding="async"`;
  const src = tag.match(/ src="([^":]+\.png)"/)?.[1];
  const width = Number(tag.match(/ width="(\d+)"/)?.[1]);
  if (src && width && !tag.includes("height")) {
    const base = src.startsWith("/") ? out : page.slice(0, page.lastIndexOf("/"));
    const size = pngSize(`${base}/${decodeURI(src)}`);
    if (size) add += ` height="${Math.round((width * size[1]) / size[0])}"`;
  }
  return add ? tag.replace(/\s*\/?>$/, `${add}>`) : tag;
}

for (const page of pages(out)) {
  const html = Deno.readTextFileSync(page);
  let slim = html.replace(POLYFILL, "");
  if (!MATH.test(html)) slim = slim.replace(MATHJAX, "");

  // The logo and header stay as they are
  const start = slim.indexOf("<main");
  if (start >= 0) {
    let seen = 0;
    slim = slim.slice(0, start) +
      slim.slice(start).replace(/<img\b[^>]*>/g, (tag) => slimImage(tag, page, seen++ === 0));
  }
  if (slim !== html) Deno.writeTextFileSync(page, slim);
}
