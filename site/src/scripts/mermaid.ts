async function renderMermaid(): Promise<void> {
  const blocks = document.querySelectorAll('pre[data-language="mermaid"]');
  if (blocks.length === 0) return;

  const { default: mermaid } = await import('mermaid');
  mermaid.initialize({ startOnLoad: false, theme: 'dark', layout: 'dagre', look: 'classic' });

  blocks.forEach((pre, i) => {
    const lines = pre.querySelectorAll('.ec-line');
    const code = Array.from(lines)
      .map((line) => line.textContent)
      .join('\n');
    const div = document.createElement('div');
    div.className = 'mermaid';
    div.id = 'mermaid-' + i;
    div.textContent = code;
    const block = pre.closest('.expressive-code') ?? pre;
    // Expressive Code puts its one stylesheet and script inside the first
    // code block on the page. Keep them when that block is a diagram.
    block.querySelectorAll('link, script').forEach((el) => document.head.append(el));
    block.replaceWith(div);
  });
  await mermaid.run();
}

renderMermaid();
document.addEventListener('astro:page-load', renderMermaid);
