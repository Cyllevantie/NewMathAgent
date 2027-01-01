import { useEffect, useState } from "react";

export function FigureCompare({ before, after }: {
  before: { label: string; url: string };
  after: { label: string; url: string };
}) {
  const [divider, setDivider] = useState(50);
  const [failedImages, setFailedImages] = useState<string[]>([]);
  useEffect(() => {
    setFailedImages([]);
  }, [before.url, after.url]);
  const fail = (url: string) =>
    setFailedImages((previous) => (previous.includes(url) ? previous : [...previous, url]));
  const failed = failedImages.includes(before.url) || failedImages.includes(after.url);

  return (
    <div className="figure-compare">
      {failed ? <p role="status">其中一张图暂不可预览。可以从下方版本卡片单独打开文件。</p> : (
        <>
          <div className="compare-stage" role="img" aria-label={before.label + "与" + after.label + "叠图"}>
            <div><img src={after.url} alt="" onError={() => fail(after.url)} /></div>
            <div style={{ clipPath: "inset(0 " + (100 - divider) + "% 0 0)" }}>
              <img src={before.url} alt="" onError={() => fail(before.url)} />
            </div>
            <i aria-hidden="true" style={{ left: divider + "%" }} />
          </div>
          <input type="range" aria-label="左右对照分界线" min={0} max={100} value={divider} onChange={(event) => setDivider(Number(event.target.value))} />
          <div className="spec-meta"><span>{before.label}</span><span>{after.label}</span></div>
        </>
      )}
    </div>
  );
}
