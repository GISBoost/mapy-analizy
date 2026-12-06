"""Builds docs/explainer/index.html (self-contained explainer page) from scripts/explainer_template.html + data/interim/explainer.json (script 10)."""
import pathlib
d = pathlib.Path("data/interim/explainer.json").read_text(encoding="utf-8")
out = pathlib.Path("docs/explainer"); out.mkdir(parents=True, exist_ok=True)
(out / "index.html").write_text(pathlib.Path("scripts/explainer_template.html").read_text(encoding="utf-8").replace("/*DATA*/null", d), encoding="utf-8")
print("docs/explainer/index.html", round((out / "index.html").stat().st_size / 1e6, 2), "MB")
