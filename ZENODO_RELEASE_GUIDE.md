# GitHub & Zenodo DOI Release Checklist

Follow these steps to publish this reproducibility package on GitHub and mint a permanent Zenodo DOI:

## 1. Create and Push the GitHub Repository

1. Create a new **public** repository on GitHub under your account (`SohaSamiii`), e.g.:  
   `pv-fleet-fault-detection-economics`
2. Unzip this package locally and initialize Git inside `pv-fleet-fault-detection-economics/`:

```bash
cd pv-fleet-fault-detection-economics
git init
git add .
git commit -m "Initial release v1.0.0: 9-stage PV fleet fault detection & operational economics pipeline"
git branch -M main
git remote add origin https://github.com/SohaSamiii/pv-fleet-fault-detection-economics.git
git push -u origin main
```

## 2. Connect GitHub to Zenodo

1. Log in to [https://zenodo.org](https://zenodo.org) using your GitHub account.
2. Navigate to **Profile (top-right) → GitHub**.
3. Click **Sync now** if your new repository does not immediately appear.
4. Toggle the switch **ON** for `SohaSamiii/pv-fleet-fault-detection-economics`.
   - Note: `.zenodo.json` and `CITATION.cff` are already included at the repository root so Zenodo will automatically populate title, creator (`Sami, Soha`), license (`MIT`), keywords, and OpenEI PVDAQ `isDerivedFrom` link.

## 3. Publish Release `v1.0.0` to Mint the DOI

1. Go to your GitHub repository → **Releases** → **Draft a new release**.
2. Set **Tag version** to `v1.0.0` and **Release title** to:  
   `v1.0.0 — Linking Unsupervised Fleet-Wide Fault Detection to Operational Economics in Utility-Scale Photovoltaic Plants`
3. Summarize the 9-stage pipeline and click **Publish release**.
4. Return to Zenodo → **GitHub** (wait ~1–2 minutes). Your permanent **Concept DOI** and **Version DOI** will appear!

## 4. Add the Minted DOI Badge Back to README & CITATION.cff

1. Copy the Zenodo DOI badge Markdown from Zenodo and replace `<ZENODO_DOI_PLACEHOLDER>` in `README.md` and add `doi: "10.5281/zenodo.XXXXXXX"` in `CITATION.cff`.
2. Commit and push the updated `README.md` and `CITATION.cff` (no need to re-release unless you want `v1.0.1`).
