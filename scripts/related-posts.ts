// Post-render: add an "อ่านต่อ" block with three related posts to every blog post.
//
// Posts are scored by the tags and English title words (mirai, GLMM) they share,
// rare ones counting more than common ones, and by appearing in the same section
// of the Start here page. A single common tag is not enough. The older
// and newer posts are skipped because blog/_post-nav.html already links them.
// Everything is read from the built site, so a new post needs no extra step.

const out = Deno.env.get("QUARTO_PROJECT_OUTPUT_DIR") ?? "_site";
const SHOW = 3;
const SERIES = ["r-tip", "tidytuesday"]; // a format, not a topic
const SAME_SECTION = 2.5;
const WORD = 0.5; // weight of a shared title word next to a shared tag

type Post = { name: string; title: string; tags: string[]; words: string[]; time: number };

const read = (path: string) => {
  try {
    return Deno.readTextFileSync(path);
  } catch {
    return "";
  }
};
const slugs = (html: string) => [...html.matchAll(/blog\/([^/"]+)\/(?:index\.html)?"/g)].map((m) => m[1]);

// Titles stay XML-escaped, which is also valid HTML
const field = (item: string, tag: string) =>
  [...item.matchAll(new RegExp(`<${tag}>(?:<!\\[CDATA\\[)?([\\s\\S]*?)(?:\\]\\]>)?</${tag}>`, "g"))].map((m) => m[1].trim());

const posts: Post[] = read(`${out}/blog/index.xml`).split("<item>").slice(1).map((item) => ({
  name: field(item, "link")[0]?.match(/blog\/([^/]+)\//)?.[1] ?? "",
  title: field(item, "title")[0] ?? "",
  tags: field(item, "category").filter((t) => !SERIES.includes(t)),
  words: [...new Set((field(item, "title")[0] ?? "").replace(/^(R Tips|tidyTuesday)[^:]*:/i, "")
    .toLowerCase().match(/[a-z][a-z0-9]{2,}/g) ?? [])],
  time: Date.parse(field(item, "pubDate")[0] ?? ""),
}));

const tally = (key: "tags" | "words") => {
  const n = new Map<string, number>();
  for (const p of posts) for (const k of p[key]) n.set(k, (n.get(k) ?? 0) + 1);
  return n;
};
const count = { tags: tally("tags"), words: tally("words") };
const shared = (p: Post, q: Post, key: "tags" | "words") =>
  q[key].filter((k) => p[key].includes(k)).reduce((sum, k) => sum + Math.log(posts.length / count[key].get(k)!), 0);
const COMMON = Math.log(posts.length / Math.max(...count.tags.values())) + 1e-9;
const sections = read(`${out}/start/index.html`).split("<section").slice(1).map((s) => new Set(slugs(s)));

const series = (p: Post) => p.title.match(/^(R Tips|tidyTuesday)\b/i)?.[1].toLowerCase() ?? "";

// Same rule as _post-nav.html: within the series if there is one, else all posts
function neighbours(p: Post): Post[] {
  const row = series(p) ? posts.filter((q) => series(q) === series(p)) : posts;
  const i = row.indexOf(p);
  return [row[i - 1], row[i + 1]].filter(Boolean);
}

function related(p: Post): Post[] {
  const skip = new Set([p, ...neighbours(p)]);
  const scored = posts
    .filter((q) => !skip.has(q))
    .map((q) => {
      let score = shared(p, q, "tags") + WORD * shared(p, q, "words");
      if (score && sections.some((s) => s.has(p.name) && s.has(q.name))) score += SAME_SECTION;
      return { q, score };
    })
    .filter((x) => x.score > 0)
    .sort((a, b) => b.score - a.score || Math.abs(a.q.time - p.time) - Math.abs(b.q.time - p.time));
  const good = scored.filter((x) => x.score > COMMON);
  return (good.length ? good : scored).slice(0, SHOW).map((x) => x.q);
}

for (const p of posts) {
  const page = `${out}/blog/${p.name}/index.html`;
  const html = read(page).replace(/<section class="post-related"[\s\S]*?<\/section>\n/, "");
  const end = html.lastIndexOf("</main>");
  const picks = related(p);
  if (end < 0 || !picks.length) continue;
  const links = picks.map((q) => `<li><a href="../${q.name}/index.html">${q.title}</a></li>`).join("");
  const block = `<section class="post-related" aria-labelledby="post-related-title">` +
    `<h2 id="post-related-title" class="no-anchor">อ่านต่อ</h2><ul>${links}</ul></section>\n`;
  Deno.writeTextFileSync(page, html.slice(0, end) + block + html.slice(end));
  if (Deno.args.includes("--list")) console.log(`${p.title}\n    ${picks.map((q) => q.title).join("\n    ")}`);
}
