import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="ODI Social Dashboard", layout="wide")
st.title("ODI Instagram Mock Dashboard")

@st.cache_data
def load_csv(path):
    df = pd.read_csv(path)
    df.columns = df.columns.astype(str).str.strip()
    return df

def to_number(x):
    if pd.isna(x):
        return np.nan
    if isinstance(x, (int, float, np.number)):
        return float(x)
    s = str(x).strip().lower().replace(",", "")
    if s in ["", "na", "n/a", "none", "null"]:
        return np.nan
    if s.endswith("k"):
        try:
            return float(s[:-1]) * 1000
        except:
            return np.nan
    if s.endswith("m"):
        try:
            return float(s[:-1]) * 1_000_000
        except:
            return np.nan
    try:
        return float(s)
    except:
        return np.nan

# Load your 3 files
posts = load_csv("posts.csv")
eng = load_csv("engagement.csv")
imgs = load_csv("images.csv")

# Clean types
for col in ["likes", "views", "comments"]:
    if col in eng.columns:
        eng[col] = eng[col].apply(to_number)

for col in ["number_likes", "number_comments"]:
    if col in imgs.columns:
        imgs[col] = imgs[col].apply(to_number)

# Merge: keep one row per post
df = posts.merge(eng, on="post_id", how="left", suffixes=("", "_eng"))

# Only bring the image-characteristics columns from images.csv (avoid duplicate text columns)
img_cols = [
    "post_id", "is_video", "image_type", "background_type", "product_visibility",
    "color_palette", "human_present"
]
img_cols = [c for c in img_cols if c in imgs.columns]
df = df.merge(imgs[img_cols].drop_duplicates(subset=["post_id"]), on="post_id", how="left")

# Create engagement_score (simple, adjustable)
df["likes_num"] = df["likes"].fillna(0)
df["comments_num"] = df["comments"].fillna(0)
df["views_num"] = df["views"].fillna(0)

df["engagement_score"] = df["likes_num"] + 3 * df["comments_num"]

# --- Filters
st.subheader("Filters")
c1, c2, c3, c4 = st.columns(4)

with c1:
    media = st.selectbox("Media type", ["All"] + sorted(df["media_type"].dropna().astype(str).unique().tolist()))

with c2:
    image_type = st.selectbox("Image type", ["All"] + sorted(df["image_type"].dropna().astype(str).unique().tolist()))

with c3:
    background = st.selectbox("Background", ["All"] + sorted(df["background_type"].dropna().astype(str).unique().tolist()))

with c4:
    human = st.selectbox("Human present", ["All"] + sorted(df["human_present"].dropna().astype(str).unique().tolist()))

filtered = df.copy()

if media != "All":
    filtered = filtered[filtered["media_type"].astype(str) == media]
if image_type != "All":
    filtered = filtered[filtered["image_type"].astype(str) == image_type]
if background != "All":
    filtered = filtered[filtered["background_type"].astype(str) == background]
if human != "All":
    filtered = filtered[filtered["human_present"].astype(str) == human]

# --- KPIs
st.subheader("Quick stats")
k1, k2, k3, k4 = st.columns(4)
k1.metric("Posts", int(len(filtered)))
k2.metric("Avg likes", int(np.nanmean(filtered["likes_num"])) if len(filtered) else 0)
k3.metric("Avg comments", float(np.nanmean(filtered["comments_num"])) if len(filtered) else 0)
k4.metric("Avg engagement score", float(np.nanmean(filtered["engagement_score"])) if len(filtered) else 0)

# --- Top posts table
st.subheader("Top posts by engagement")
show_cols = [
    "post_id", "post_date", "post_url", "media_type",
    "image_type", "background_type", "product_visibility",
    "color_palette", "human_present",
    "likes_num", "views_num", "comments_num", "engagement_score",
    "caption"
]
show_cols = [c for c in show_cols if c in filtered.columns]

st.dataframe(
    filtered.sort_values("engagement_score", ascending=False)[show_cols].head(15),
    use_container_width=True
)

# --- What tends to work
st.subheader('Simple "what works" check (avg engagement score)')
w1, w2 = st.columns(2)

with w1:
    if "image_type" in filtered.columns:
        tmp = (filtered.groupby("image_type", dropna=False)["engagement_score"]
               .mean().sort_values(ascending=False).reset_index()
               .rename(columns={"engagement_score": "avg_engagement_score"}))
        st.dataframe(tmp, use_container_width=True)
    else:
        st.write("No image_type column found.")

with w2:
    if "background_type" in filtered.columns:
        tmp2 = (filtered.groupby("background_type", dropna=False)["engagement_score"]
                .mean().sort_values(ascending=False).reset_index()
                .rename(columns={"engagement_score": "avg_engagement_score"}))
        st.dataframe(tmp2, use_container_width=True)
    else:
        st.write("No background_type column found.")
