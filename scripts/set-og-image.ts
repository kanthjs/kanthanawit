// Post-render: point each blog post's share image at its title card.
// Cards are drawn by scripts/make-og.py; a post without one keeps the site
// default from _quarto.yml. Runs in Quarto's own Deno, so CI needs nothing extra.

const out = Deno.env.get("QUARTO_PROJECT_OUTPUT_DIR") ?? "_site";
const missing: string[] = [];

for (const post of Deno.readDirSync(`${out}/blog`)) {
  if (!post.isDirectory) continue;
  const page = `${out}/blog/${post.name}/index.html`;
  let html: string;
  try {
    html = Deno.readTextFileSync(page);
  } catch {
    continue; // folder without a page
  }
  if (!html.includes('property="og:title"')) continue; // drafts render blank

  try {
    Deno.statSync(`images/og/${post.name}.jpg`);
  } catch {
    missing.push(post.name);
    continue;
  }
  const updated = html.replace(
    /(<meta (?:property="og:image"|name="twitter:image") content="https?:\/\/[^/"]+)\/[^"]*"/g,
    `$1/images/og/${post.name}.jpg"`,
  );
  if (updated !== html) Deno.writeTextFileSync(page, updated);
}

if (missing.length) {
  console.log(`No share image, run python scripts/make-og.py: ${missing.join(", ")}`);
}
