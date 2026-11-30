import type { LoadCase, Project } from "../workspace/model";
import { useStore } from "../workspace/store";
import { readoutOf, shareOfIndex, trackMarks } from "./frames";
import { renderSymbols } from "../components/Symbols";
import { useStageData } from "./useStageData";

const THUMB = 14; // px, the width of the range thumb in views.css

/**
 * One strain slider for the drawings, the 3D view and the material curve. It steps from engine frame to engine frame
 * and keeps its place as a share of the track, so it stays put when the load case changes.
 */
export function StrainSlider({ project, loadCase }: { project: Project; loadCase: LoadCase }) {
  const { explain, setSlider } = useStore();
  const data = useStageData(project, loadCase);
  if (!data) return null;
  const count = data.frames.length;
  const marks = trackMarks(data.frames);
  return (
    <div className="slider-row">
      <label htmlFor="load-slider">{explain ? "Load it" : "Strain"}</label>
      <div className="track">
        {marks.map((mark) => (
          <span
            key={mark.key}
            className={`mark${mark.share === 0 ? " at-start" : mark.share === 1 ? " at-end" : ""}`}
            style={{ left: `calc(${mark.share * 100}% + ${((0.5 - mark.share) * THUMB).toFixed(1)}px)` }}
          >
            {mark.label}
          </span>
        ))}
        <input
          id="load-slider"
          type="range"
          min={0}
          max={count - 1}
          step={1}
          value={data.index}
          aria-valuetext={readoutOf(data.frame, data.hogging)}
          onChange={(e) => setSlider(shareOfIndex(count, Number(e.target.value)))}
        />
      </div>
      <output aria-live="polite">{renderSymbols(readoutOf(data.frame, data.hogging))}</output>
    </div>
  );
}
