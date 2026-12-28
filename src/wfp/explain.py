"""Explainability with SHAP (Lundberg & Lee, 2017) for the tree-based exit model."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import shap  # noqa: E402

from . import config, plots  # noqa: E402

FEATURE_LABELS = {
    "age": "Age", "tenure": "Tenure (years)", "age_at_hire": "Age at hire",
    "months_to_regular_age": "Months to statutory retirement age",
    "months_to_long_insured_age": "Months to 'long-insured' age (45 years)",
    "career_track": "Career track (eD..hD)", "fte": "FTE", "n_promotions": "Promotions since 2012",
    "civil_servant": "Civil servant", "female": "Female", "fixed_term": "Fixed-term contract",
    "part_time": "Part-time", "is_leadership": "Leadership post", "is_key_position": "Key position",
    "surge_post": "Temporary surge post",
}


def _label(name: str) -> str:
    if name.startswith("org_unit_"):
        return f"Office {name.split('_')[-1]}"
    return FEATURE_LABELS.get(name, name)


def shap_values_for_class(model, X: pd.DataFrame, cls: int):
    """SHAP values (probability scale for forests, log-odds for boosting) for one class."""
    prep, clf = model.named_steps["prep"], model.named_steps["clf"]
    Xt = pd.DataFrame(prep.transform(X), columns=prep.get_feature_names_out(), index=X.index)
    explainer = shap.TreeExplainer(clf)
    sv = explainer.shap_values(Xt)
    sv = np.asarray(sv)
    # shap returns (n, features, classes) in recent versions, a list per class in older ones
    if sv.ndim == 3 and sv.shape[0] == len(Xt):
        values = sv[:, :, cls]
    else:
        values = sv[cls]
    return values, Xt


def shap_importance(model, X: pd.DataFrame, prefix: str, model_name: str) -> pd.DataFrame:
    rows = []
    for cls in (config.CLASS_RETIRE, config.CLASS_OTHER):
        values, Xt = shap_values_for_class(model, X, cls)
        cname = config.CLASS_NAMES[cls]
        imp = pd.Series(np.abs(values).mean(axis=0), index=[_label(c) for c in Xt.columns])
        rows.append(imp.rename("mean_abs_shap").reset_index().rename(columns={"index": "feature"})
                    .assign(target=cname))
        plots.bar_h(imp.nlargest(12), f"{prefix}_shap_importance_{cname}",
                    f"{cname.replace('_', ' ').capitalize()}: mean |SHAP| ({model_name})",
                    "Mean |SHAP value|")
        shap.summary_plot(values, Xt.rename(columns=_label), show=False, max_display=12,
                          plot_size=(7.5, 5))
        plt.title(f"{cname.replace('_', ' ').capitalize()}: SHAP values ({model_name})")
        plt.tight_layout()
        plt.savefig(config.FIGURE_DIR / f"{prefix}_shap_beeswarm_{cname}.png", dpi=200,
                    facecolor="white")
        plt.close("all")
    out = pd.concat(rows, ignore_index=True).sort_values(["target", "mean_abs_shap"],
                                                          ascending=[True, False])
    out.to_csv(config.METRICS_DIR / f"{prefix}_shap_importance.csv", index=False)
    return out
