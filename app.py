"""Interactive educational dashboard for public ClinVar evidence."""

import pandas as pd
import plotly.express as px
import streamlit as st

from genescope.core import ORDER, metrics
from genescope.db import load

st.set_page_config(
    page_title="GeneScope | Genomic evidence", page_icon="🧬", layout="wide"
)
COLORS = {
    "Pathogenic / likely": "#FF8D82",
    "Benign / likely": "#55E6C1",
    "Uncertain": "#E7BF75",
    "Conflicting": "#AA9CFF",
    "Other / not provided": "#678198",
}


@st.cache_data(ttl=300)
def snapshot():
    """Cache the database snapshot briefly to keep interactions responsive."""
    return load()


def chart(fig):
    """Apply consistent visual styling to scientific plots."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#C9DCE8", size=13),
        margin=dict(l=12, r=12, t=25, b=15),
        legend_title_text="",
        legend=dict(orientation="h", y=-0.2),
        height=340,
    )
    fig.update_xaxes(gridcolor="#233B4A")
    fig.update_yaxes(gridcolor="#233B4A")
    st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False})


st.markdown(
    """<style>
.block-container {
  max-width: 1450px;
  padding-top: 2rem;
  padding-bottom: 4rem;
}
.hero {
  border: 1px solid #264655;
  border-radius: 20px;
  padding: 32px 38px;
  margin-bottom: 24px;
  background:
    radial-gradient(ellipse at 85% 20%, #174b50 0%, transparent 55%),
    linear-gradient(120deg, #102536, #0b1928);
  position: relative;
  overflow: hidden;
}
.hero h1 {
  font-size: clamp(2rem, 5vw, 4rem);
  letter-spacing: -0.06em;
  margin: 8px 0;
  color: #f1fafc;
  line-height: 1.04;
}
.hero p {
  color: #a8c6d3;
  max-width: 680px;
  font-size: 1.05rem;
}
.eyebrow {
  font-size: 0.72rem;
  letter-spacing: 0.23em;
  font-weight: 700;
  color: #55e6c1;
}
.hero .mark {
  position: absolute;
  right: 35px;
  top: 20px;
  opacity: 0.38;
  font-size: 100px;
  color: #55e6c1;
  pointer-events: none;
}
[data-testid="stMetric"] {
  background: #102332;
  border: 1px solid #254150;
  border-radius: 15px;
  padding: 18px;
}
[data-testid="stMetricValue"] {
  color: #55e6c1;
  font-weight: 600;
}
[data-testid="stSidebar"] {
  border-right: 1px solid #254150;
}
.stTabs [data-baseweb="tab-list"] {
  gap: 20px;
}
.stTabs [data-baseweb="tab"] {
  font-weight: 600;
}
h2,
h3 {
  letter-spacing: -0.035em;
}
@media (max-width: 700px) {
  .hero {
    padding: 24px;
  }
  .hero .mark {
    display: none;
  }
}
</style>"""
    '<div class="hero">'
    '<div class="mark">⌬</div>'
    '<div class="eyebrow">GENESCOPE / OPEN GENOMIC EVIDENCE</div>'
    "<h1>Read the variation.<br>Explore the evidence.</h1>"
    "<p>A public-data observatory for human genetic variation, clinical "
    "classifications and the limits of genomic evidence.</p>"
    "</div>",
    unsafe_allow_html=True,
)
try:
    data, meta = snapshot()
except Exception:
    st.error(
        "The ClinVar snapshot is unavailable. Check the ingest service logs; "
        "no synthetic records are displayed."
    )
    st.stop()
if data.empty or not meta:
    st.warning("No snapshot available.")
    st.stop()
with st.sidebar:
    st.title("GeneScope")
    st.caption("RESEARCH WORKSPACE · GRCh38")
    genes = st.multiselect(
        "Genes", sorted(data.gene.unique()), default=sorted(data.gene.unique())
    )
    categories = st.multiselect(
        "Clinical classification", list(COLORS), default=list(COLORS)
    )
    chromosomes = st.multiselect(
        "Chromosomes (all if empty)", [c for c in ORDER if c in set(data.chromosome)]
    )
    query = st.text_input("Search variant or condition")
    st.divider()
    st.caption("Snapshot retrieved: " + str(meta[1]))
    st.markdown("[NCBI ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/)")
    st.caption("Educational research only. Not a diagnostic tool.")
filtered = data[data.gene.isin(genes) & data.category.isin(categories)].copy()
if chromosomes:
    filtered = filtered[filtered.chromosome.isin(chromosomes)]
if query:
    filtered = filtered[
        filtered.name.str.contains(query, case=False, regex=False, na=False)
        | filtered.conditions.str.contains(query, case=False, regex=False, na=False)
        | filtered.variation_id.str.contains(query, regex=False, na=False)
    ]
st.caption(
    f"FILTERED VIEW / {len(filtered):,} variant–gene records ·"
    " selected genes only · not population prevalence"
)
if filtered.empty:
    st.info("No records match the selected filters.")
    st.stop()
m = metrics(filtered)
for col, label, key in zip(
    st.columns(4),
    [
        "Distinct variants",
        "Genes represented",
        "Uncertain variants",
        "Conflicting variants",
    ],
    ["variants", "genes", "uncertain", "conflicting"],
):
    col.metric(label, f"{m[key]:,}")
overview, atlas, evidence, methods = st.tabs(
    [
        "01 / Overview",
        "02 / Chromosome atlas",
        "03 / Evidence explorer",
        "04 / Methodology",
    ]
)
with overview:
    left, right = st.columns(2)
    with left:
        st.subheader("Clinical classification")
        counts = filtered.groupby("category", as_index=False).size()
        chart(
            px.pie(
                counts,
                names="category",
                values="size",
                hole=0.66,
                color="category",
                color_discrete_map=COLORS,
            )
        )
        st.caption("Counts of variant–gene records, not people or disease cases.")
    with right:
        st.subheader("Gene evidence landscape")
        counts = filtered.groupby(["gene", "category"], as_index=False).size()
        chart(
            px.bar(
                counts,
                x="gene",
                y="size",
                color="category",
                color_discrete_map=COLORS,
                labels={"size": "Records", "gene": "Gene"},
            )
        )
    st.subheader("Last evaluation timeline")
    dated = filtered.assign(
        year=pd.to_datetime(filtered.evaluated, errors="coerce").dt.year
    ).dropna(subset=["year"])
    if not dated.empty:
        dated["year"] = dated.year.astype(int)
        chart(
            px.bar(
                dated.groupby(["year", "category"], as_index=False).size(),
                x="year",
                y="size",
                color="category",
                color_discrete_map=COLORS,
                labels={"size": "Records"},
            )
        )
    st.caption(
        "Most recent evaluation date in the snapshot; not historical growth or disease incidence."
    )
with atlas:
    st.subheader("Chromosome distribution")
    counts = filtered.groupby(["chromosome", "category"], as_index=False).size()
    chart(
        px.bar(
            counts,
            x="chromosome",
            y="size",
            color="category",
            category_orders={"chromosome": ORDER},
            color_discrete_map=COLORS,
            labels={"size": "Records"},
        )
    )
    st.subheader("Genomic position explorer")
    chromosome = st.selectbox(
        "Focus chromosome",
        sorted(
            filtered.chromosome.unique(),
            key=lambda c: ORDER.index(c) if c in ORDER else 100,
        ),
    )
    positions = filtered[
        (filtered.chromosome == chromosome) & filtered.position.notna()
    ].copy()
    if not positions.empty:
        positions["position_mb"] = positions.position.astype(float) / 1e6
        chart(
            px.scatter(
                positions,
                x="position_mb",
                y="gene",
                color="category",
                color_discrete_map=COLORS,
                hover_data=["variation_id", "name"],
                render_mode="webgl",
                labels={"position_mb": "GRCh38 position (Mb)"},
            )
        )
    st.caption(
        "Only selected genes are represented. Positions are reference-genome coordinates."
    )
with evidence:
    st.subheader("Review status")
    review = filtered.groupby("review", as_index=False).size().sort_values("size")
    chart(
        px.bar(
            review,
            x="size",
            y="review",
            orientation="h",
            labels={"size": "Records", "review": "Review status"},
            color_discrete_sequence=["#55E6C1"],
        )
    )
    st.subheader("Variant records")
    table = filtered.copy()
    table["ClinVar"] = (
        "https://www.ncbi.nlm.nih.gov/clinvar/variation/"
        + table.variation_id.astype(str)
        + "/"
    )
    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True,
        column_config={
            "ClinVar": st.column_config.LinkColumn("Source", display_text="Open record")
        },
    )
    st.download_button(
        "Export filtered records (CSV)",
        table.to_csv(index=False).encode(),
        "genescope-filtered.csv",
        "text/csv",
    )
with methods:
    st.subheader("Provenance & interpretation")
    st.markdown(
        "GeneScope uses the public ClinVar variant summary, restricted to "
        "GRCh38 and configured exact gene symbols. Records are deduplicated by "
        "variation ID and gene. Clinical significance is grouped for display; "
        "original labels and review status remain available. No imputation, "
        "individual patient data or machine-learning prediction is used.\n"
        "\n"
        "ClinVar is a submitted evidence archive. A classification may change "
        "and does not establish an individual's diagnosis or risk. Counts "
        "reflect the scope and submission patterns of this dataset, not "
        "population frequencies. The last evaluated date is not a historical "
        "snapshot date. Multi-gene labels are excluded by exact matching. "
        "Somatic classifications are not separately analyzed.\n"
        "\n"
        "[ClinVar documentation](https://www.ncbi.nlm.nih.gov/clinvar/docs/) · "
        "[Download documentation]"
        "(https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/)"
    )
    st.code(
        f"Source: {meta[0]}\nRetrieved: {meta[1]}\nSHA-256: {meta[2]}\nGenes: {meta[3]}"
    )
