"use client";

import { useEffect, useRef } from "react";

/**
 * Watches the DOM for mermaid code blocks (rendered by CopilotKit's markdown)
 * and replaces them with rendered SVG diagrams.
 */
export default function MermaidAutoRenderer() {
  const renderingRef = useRef(false);

  useEffect(() => {
    let mermaidModule: typeof import("mermaid") | null = null;
    let counter = 0;

    const renderBlocks = async () => {
      if (renderingRef.current) return;
      renderingRef.current = true;

      try {
        if (!mermaidModule) {
          mermaidModule = await import("mermaid");
          mermaidModule.default.initialize({
            startOnLoad: false,
            theme: "dark",
            themeVariables: {
              darkMode: true,
              primaryColor: "#3b82f6",
              primaryTextColor: "#e5e7eb",
              primaryBorderColor: "#4b5563",
              lineColor: "#6b7280",
              secondaryColor: "#1f2937",
              tertiaryColor: "#111827",
            },
          });
        }

        const blocks = document.querySelectorAll(
          'code.language-mermaid:not([data-rendered])'
        );

        for (const block of blocks) {
          const source = block.textContent?.trim();
          if (!source) continue;

          block.setAttribute("data-rendered", "true");
          const id = `mermaid-chat-${counter++}`;

          try {
            const { svg } = await mermaidModule.default.render(id, source);
            const wrapper = document.createElement("div");
            wrapper.className =
              "overflow-auto rounded bg-gray-900 p-3 my-2 [&_svg]:max-w-full";
            wrapper.style.opacity = "0";
            wrapper.style.transform = "translateY(4px)";
            wrapper.style.transition = "opacity 0.4s ease-out, transform 0.4s ease-out";
            wrapper.innerHTML = svg;

            // Trigger fade-in after insert
            requestAnimationFrame(() => {
              wrapper.style.opacity = "1";
              wrapper.style.transform = "translateY(0)";
            });

            const pre = block.closest("pre") || block.parentElement;
            pre?.replaceWith(wrapper);
          } catch {
            // Leave the code block as-is if mermaid syntax is invalid
          }
        }
      } finally {
        renderingRef.current = false;
      }
    };

    // Also hide CopilotKit dev inspector button (CSS :has() is unreliable here)
    const hideInspector = () => {
      document
        .querySelectorAll<HTMLElement>('img[alt="Inspector logo"]')
        .forEach((img) => {
          const btn = img.closest("button");
          if (btn) btn.style.display = "none";
        });
    };

    const observer = new MutationObserver(() => {
      setTimeout(renderBlocks, 100);
      hideInspector();
    });

    observer.observe(document.body, { childList: true, subtree: true });
    renderBlocks();
    hideInspector();

    return () => observer.disconnect();
  }, []);

  return (
    <style
      dangerouslySetInnerHTML={{
        __html: `cpk-web-inspector { display: none !important; }`,
      }}
    />
  );
}
