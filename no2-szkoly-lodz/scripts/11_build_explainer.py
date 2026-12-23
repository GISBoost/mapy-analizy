"""Builds ../badanie-no2-szkoly-lodz/index.html (self-contained explainer page) from scripts/explainer_template.html + data/interim/explainer.json (script 10)."""
import pathlib
d = pathlib.Path("data/interim/explainer.json").read_text(encoding="utf-8")
out = pathlib.Path("../badanie-no2-szkoly-lodz"); out.mkdir(parents=True, exist_ok=True)
(out / "index.html").write_text(pathlib.Path("scripts/explainer_template.html").read_text(encoding="utf-8").replace("/*DATA*/null", d), encoding="utf-8")
print("../badanie-no2-szkoly-lodz/index.html", round((out / "index.html").stat().st_size / 1e6, 2), "MB")
