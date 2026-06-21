import sys
from pathlib import Path

# ensure project root is on the path when launched from ui/
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv()

import streamlit as st
from app.store import ReviewStore
from app.schema import ReviewStatus
from app.export import ExportWriter
from app.pipeline import Pipeline
from app.providers import MockMedGemmaProvider

DB_PATH = "data/reviews.db"
STATUS_ICON = {
    "pending":  "🟡",
    "approved": "🟢",
    "edited":   "🔵",
    "rejected": "🔴",
}


# ------------------------------------------------------------------
# Page config
# ------------------------------------------------------------------

st.set_page_config(
    page_title="MedGemma Prescription Review",
    page_icon="💊",
    layout="wide",
)


# ------------------------------------------------------------------
# Shared store
# ------------------------------------------------------------------

@st.cache_resource
def get_store() -> ReviewStore:
    return ReviewStore(db_path=DB_PATH)


store = get_store()


# ------------------------------------------------------------------
# Sidebar — record list + pipeline runner
# ------------------------------------------------------------------

with st.sidebar:
    st.title("💊 MedGemma Review")
    st.caption("Prescription Extraction Reviewer")
    st.divider()

    # Run pipeline
    input_folder = st.selectbox("Input folder", ["fixtures/images", "fixtures/texts"])

    provider_choice = st.radio(
        "Provider",
        ["Mock (regex — offline)", "Google Gemma (AI — needs API key)"],
        index=0,
    )

    if provider_choice == "Google Gemma (AI — needs API key)":
        import os
        if not os.environ.get("GOOGLE_API_KEY"):
            st.warning("GOOGLE_API_KEY not found in .env — Google Gemma will fail.")

    if st.button("▶ Run Pipeline", use_container_width=True):
        try:
            if provider_choice == "Google Gemma (AI — needs API key)":
                from app.providers.google_gemma_provider import GoogleGemmaProvider
                provider = GoogleGemmaProvider()
                spinner_msg = f"Processing {input_folder} with Google Gemma (this may take a few minutes)..."
            else:
                provider = MockMedGemmaProvider()
                spinner_msg = f"Processing {input_folder} with Mock provider..."

            with st.spinner(spinner_msg):
                pipeline = Pipeline(provider=provider, store=store)
                new_records = pipeline.run_folder(input_folder)
            st.success(f"{len(new_records)} record(s) processed.")
            st.rerun()
        except Exception as e:
            st.error(f"Pipeline failed: {e}")

    st.divider()

    # Filters
    filter_choice = st.selectbox(
        "Filter by status",
        ["All", "pending", "approved", "edited", "rejected"],
    )
    file_type_choice = st.selectbox(
        "Filter by file type",
        ["All", "Images", "Texts"],
    )

    if filter_choice == "All":
        records = store.list_all()
    else:
        records = store.list_by_status(ReviewStatus(filter_choice))

    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff"}
    TEXT_EXTS  = {".txt"}
    if file_type_choice == "Images":
        records = [r for r in records if Path(r.source_file).suffix.lower() in IMAGE_EXTS]
    elif file_type_choice == "Texts":
        records = [r for r in records if Path(r.source_file).suffix.lower() in TEXT_EXTS]

    st.caption(f"{len(records)} record(s)")

    # Record buttons
    for rec in records:
        icon = STATUS_ICON.get(rec.review.status.value, "⚪")
        label = f"{icon}  {Path(rec.source_file).name}"
        if st.button(label, key=f"btn_{rec.record_id}", use_container_width=True):
            st.session_state["selected_id"] = rec.record_id


# ------------------------------------------------------------------
# Main area
# ------------------------------------------------------------------

selected_id = st.session_state.get("selected_id")

if not selected_id:
    st.markdown("## Welcome")
    st.info("Run the pipeline from the sidebar to process prescriptions, then select a record to review.")
    st.stop()

record = store.get(selected_id)
if record is None:
    st.error("Record not found — it may have been deleted.")
    st.stop()

# Header
status_icon = STATUS_ICON.get(record.review.status.value, "⚪")
st.markdown(f"## {status_icon} {Path(record.source_file).name}")
st.caption(f"Record ID: `{record.record_id}`  ·  Source: `{record.source_file}`")
st.divider()

# Two-column layout
left, right = st.columns([1, 1], gap="large")

# ---- Left: source prescription ----
with left:
    st.subheader("Source Prescription")
    src = Path(record.source_file)
    if src.exists():
        if src.suffix == ".txt":
            st.code(src.read_text(encoding="utf-8"), language=None)
        elif src.suffix in {".png", ".jpg", ".jpeg", ".bmp"}:
            st.image(str(src), use_container_width=True)
        else:
            st.warning(f"Cannot preview file type: {src.suffix}")
    else:
        st.warning(f"Source file not found: `{src}`")

# ---- Right: extracted data ----
with right:
    tab_fields, tab_raw, tab_meta = st.tabs(["Extracted Fields", "Raw JSON", "Run Metadata"])

    with tab_fields:
        ext = record.extracted

        st.markdown("#### Hospital")
        c1, c2 = st.columns(2)
        c1.markdown(f"**Name:** {ext.hospital_name or '—'}")
        c2.markdown(f"**Address:** {ext.hospital_address or '—'}")

        st.markdown("#### Patient & Prescriber")
        c3, c4 = st.columns(2)
        c3.markdown(f"**Patient:** {ext.patient_name or '—'}")
        if ext.patient_age:
            c3.markdown(f"**Age:** {ext.patient_age}")
        c4.markdown(f"**Prescriber:** {ext.prescriber_name or '—'}")
        st.markdown(f"**Date:** {ext.prescription_date or '—'}")

        st.markdown("#### Medications")
        if not ext.medications:
            st.info("No medications extracted.")
        for i, med in enumerate(ext.medications, 1):
            with st.expander(
                f"{i}. {med.medication_name or 'Unknown'}  —  "
                f"{med.dosage or '?'} {med.unit or ''}"
            ):
                mc1, mc2 = st.columns(2)
                mc1.markdown(f"**Dosage:** {med.dosage or '—'} {med.unit or ''}")
                mc2.markdown(f"**Route:** {med.route or '—'}")
                mc1.markdown(f"**Frequency:** {med.frequency or '—'}")
                mc2.markdown(f"**Duration:** {med.duration or '—'}")
                if med.special_instructions:
                    st.markdown(f"**Instructions:** {med.special_instructions}")
                if med.uncertainty_notes:
                    st.warning(f"⚠ {med.uncertainty_notes}")

    with tab_raw:
        st.json(record.extracted.model_dump())

    with tab_meta:
        m = record.run_metadata
        st.markdown(f"**Model:** `{m.model_name}` `{m.model_version or ''}`")
        st.markdown(f"**Runtime:** `{m.runtime.value}`")
        st.markdown(f"**Latency:** {m.latency_ms} ms")
        st.markdown(f"**Prompt Template:** `{m.prompt_template or '—'}`")

# ------------------------------------------------------------------
# Review panel
# ------------------------------------------------------------------

st.divider()
st.subheader("Review")

current = record.review
st.markdown(
    f"**Status:** {STATUS_ICON.get(current.status.value, '⚪')} `{current.status.value}`"
)
if current.reviewer_notes:
    st.info(f"Notes: {current.reviewer_notes}")

notes = st.text_area(
    "Reviewer notes (optional)",
    value=current.reviewer_notes or "",
    key=f"notes_{selected_id}",
)

col_a, col_b, col_c = st.columns(3)

if col_a.button("✅ Approve", use_container_width=True, key=f"approve_{selected_id}"):
    store.update_review(selected_id, ReviewStatus.approved, notes or None)
    st.success("Marked as Approved.")
    st.rerun()

if col_b.button("✏️ Mark Edited", use_container_width=True, key=f"edit_{selected_id}"):
    store.update_review(selected_id, ReviewStatus.edited, notes or None)
    st.success("Marked as Edited.")
    st.rerun()

if col_c.button("❌ Reject", use_container_width=True, key=f"reject_{selected_id}"):
    store.update_review(selected_id, ReviewStatus.rejected, notes or None)
    st.success("Marked as Rejected.")
    st.rerun()

# ------------------------------------------------------------------
# Export
# ------------------------------------------------------------------

st.divider()
st.subheader("Export All Records")

all_records = store.list_all()
exp1, exp2 = st.columns(2)

json_str = ExportWriter().to_json_str(all_records)
exp1.download_button(
    "⬇ Download JSON",
    data=json_str,
    file_name="reviewed_records.json",
    mime="application/json",
    use_container_width=True,
)

csv_str = ExportWriter().to_csv_str(all_records)
exp2.download_button(
    "⬇ Download CSV",
    data=csv_str,
    file_name="reviewed_records.csv",
    mime="text/csv",
    use_container_width=True,
)

st.caption(f"Total records in DB: {store.count()}")
