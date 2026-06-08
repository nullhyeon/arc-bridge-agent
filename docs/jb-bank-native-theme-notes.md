# JB Bank Native Theme Notes

## Sources

- 전북은행 공식 홈페이지: https://www.jbbank.co.kr/MAIN.act
- JB금융그룹 CI: https://www.jbfg.com/en/about/ci.do
- Google Play 쏙뱅크 listing: https://play.google.com/store/apps/details?hl=ko&id=kr.co.jbbank.privatebank

## Product Cues To Reuse

- Use bank task language: 계좌조회, 즉시이체, 거래내역, 서류제출, 금융소비자보호.
- Make Agent Runtime feel embedded in the banking workflow, not like a separate AI app.
- Treat document submission as a native banking task similar to 원클릭서류제출.
- Treat transfer pre-review as an extension of safe transfer and officer review.

## Visual Cues To Reuse

- Bright banking surface with white and pale gray sections.
- Navy/blue primary action tone.
- Compact navigation and task-first labels.
- Restrained status badges for review, success, and blocked states.

## CI Boundaries

- Do not redraw or recolor JB Financial Group or Jeonbuk Bank logo assets.
- If a logo is used, use an official image asset without shape or color modification.
- If official logo usage is uncertain, use text labels such as `전북은행 Agent Runtime` and `JB Bank Host`.

## Initial CSS Token Direction

```css
:root {
  --jb-navy: #17345f;
  --jb-blue: #0069b4;
  --jb-blue-soft: #eaf4ff;
  --jb-surface: #ffffff;
  --jb-surface-muted: #f4f6f8;
  --jb-border: #d8dee8;
  --jb-text: #1f2937;
  --jb-text-muted: #667085;
  --jb-review: #b7791f;
  --jb-review-bg: #fff7df;
  --jb-success: #16803c;
  --jb-success-bg: #e8f6ee;
  --jb-danger: #b42318;
  --jb-danger-bg: #fff1f0;
}
```
