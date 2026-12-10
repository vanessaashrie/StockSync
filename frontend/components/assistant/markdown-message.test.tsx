import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { MarkdownMessage } from "./markdown-message";

describe("MarkdownMessage", () => {
  it("renders bold, lists, tables, code, and links", () => {
    const html = renderToStaticMarkup(
      <MarkdownMessage
        content={[
          "**Low Stock Alert**",
          "- Maggi: 5 packets",
          "",
          "| Product | Stock |",
          "| --- | ---: |",
          "| Atta | 12 |",
          "`stock_quantity`",
          "[StockSync](https://example.com)",
        ].join("\n")}
      />
    );

    expect(html).toContain("<strong");
    expect(html).toContain("<ul");
    expect(html).toContain("<table");
    expect(html).toContain("<code");
    expect(html).toContain('href="https://example.com"');
  });

  it("does not render arbitrary HTML or script content", () => {
    const html = renderToStaticMarkup(
      <MarkdownMessage content={'<script>alert("x")</script>\n<img src=x onerror=alert(1)>'} />
    );

    expect(html).not.toContain("<script");
    expect(html).not.toContain("<img");
  });
});
