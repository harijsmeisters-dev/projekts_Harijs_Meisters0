import os
import json
from pathlib import Path
from datetime import datetime, UTC

MODE = os.environ.get('ACM_MODE', 'mock')
OUTPUT_DIR = Path('outputs')
SAMPLE_DIR = Path('sample_inputs')
PROMPT_TEMPLATE = Path('prompt.md')

OUTPUT_DIR.mkdir(exist_ok=True)
SAMPLE_DIR.mkdir(exist_ok=True)

EXAMPLE_JD = SAMPLE_DIR / 'jd.txt'
EXAMPLE_CVS = [SAMPLE_DIR / f'cv{i}.txt' for i in (1,2,3)]

if not EXAMPLE_JD.exists():
    EXAMPLE_JD.write_text("Meklejam programmetaju ar pieredzi Python, REST API un ML.")

for i,cv in enumerate(EXAMPLE_CVS, start=1):
    if not cv.exists():
        cv.write_text(f"Kandidats {i} - Python ({2*i} gadi), REST API, Git.")

def read_text(path: Path) -> str:
    return path.read_text(encoding='utf-8')

def build_prompt(jd_text: str, cv_text: str, cv_name: str) -> str:
    instr = "Tu esi HR asistents. Salidzini JD un CV, atbildi tikai JSON ar match_score, summary, strengths, missing_requirements, verdict."
    return f"---\nJOB DESCRIPTION:\n{jd_text}\n---\nCANDIDATE CV ({cv_name}):\n{cv_text}\n---\n{instr}\nTemperature <= 0.3. JSON only."

def call_model(prompt: str, mode: str = 'mock') -> str:
    if mode == 'mock':
        score = 0
        strengths = []
        missing = []
        reqs = ["Python", "Git", "REST", "ML", "English"]
        present = [r for r in reqs if r.lower() in prompt.lower()]
        score = min(100, 30 + 15*len(present))
        for r in present:
            strengths.append(r)
        missing = [r for r in reqs if r not in strengths]
        verdict = 'strong match' if score >= 65 else 'possible match' if score >= 40 else 'not a match'
        result = {"match_score": score, "summary": f"Match score {score}.", "strengths": strengths, "missing_requirements": missing, "verdict": verdict}
        return json.dumps(result, ensure_ascii=False)
    else:
        raise NotImplementedError

def save_json_for_cv(cv_index: int, content: str):
    path = OUTPUT_DIR / f'cv{cv_index}.json'
    obj = json.loads(content)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    return path

def generate_report_md(cv_index: int, json_path: Path):
    outmd = OUTPUT_DIR / f'cv{cv_index}_report.md'
    data = json.loads(json_path.read_text(encoding='utf-8'))
    md = []
    md.append(f"# CV {cv_index} - Atbilstiba")
    md.append(f"**Datums:** {datetime.now(UTC).isoformat()} UTC")
    md.append('\n## Kopsavilkums')
    md.append(data.get('summary',''))
    md.append('\n## Match score')
    md.append(str(data.get('match_score','')))
    md.append('\n## Stipras puses')
    for s in data.get('strengths',[]): md.append(f"- {s}")
    md.append('\n## Trukumi')
    for m in data.get('missing_requirements',[]): md.append(f"- {m}")
    md.append('\n## Spriedums')
    md.append(data.get('verdict',''))
    outmd.write_text('\n'.join(md), encoding='utf-8')
    return outmd

def main():
    jd_text = read_text(EXAMPLE_JD)
    for idx, cv_path in enumerate(EXAMPLE_CVS, start=1):
        cv_text = read_text(cv_path)
        prompt = build_prompt(jd_text, cv_text, cv_path.name)
        prompt_file = OUTPUT_DIR / f'cv{idx}_prompt.md'
        prompt_file.write_text(prompt, encoding='utf-8')
        try:
            raw_output = call_model(prompt, mode=MODE)
        except NotImplementedError:
            raw_output = call_model(prompt, mode='mock')
        json_path = save_json_for_cv(idx, raw_output)
        generate_report_md(idx, json_path)

if __name__ == '__main__':
    main()