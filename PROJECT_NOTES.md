# EEG Motor Imagery Mini Project: Notes

Advanced Machine Learning, WS 2026/27, Cognitive Systems Lab, University of Bremen

## 1. The assignment
1. Download the **EEGMMIDB** dataset (PhysioNet) and use the motor-imagery runs from one or a few participants.
2. Build a classification pipeline that starts from raw EEG: loading, preprocessing (filtering), train/test split, training, optional hyperparameter tuning, and evaluation.
3. Implement two networks: **EEGNet** and **Shallow ConvNet**.
4. List at least 5 conceptual similarities/differences between them.
5. Make at least 2 kinds of plots comparing performance, and interpret them, including how reliable the results are (consistency, significance).

## 2. What has been done so far
| Step | Status |
|---|---|
| Added `physionet.org` to the cloud environment's allowed hosts | ✅ |
| Downloaded subjects 1–10, runs 6/10/14 (74 MB, in `data/`, git-ignored) | ✅ |
| Created `.gitignore` (excludes `data/`) | ✅ committed |
| Built `eeg_motor_imagery.ipynb` (complete pipeline) | ✅ committed (not yet executed) |
| Full notebook run on the cloud CPU (4 cores, no GPU) | ✅ took ~1 h 55 min |
| Interpretation written (notebook section 9, summary below) | ✅ |
| Local setup on your own PC (RTX 3050, 4 GB) | ⏳ needs your computer connected, or run the steps in section 7 yourself |

Branch: `claude/beautiful-cerf-pf1bay` in `danishtagar/danishtagar`.

## 3. Data
* **Dataset:** EEGMMIDB, 109 subjects, 64 channels, 160 Hz, EDF files.
* **Runs used:** **6, 10, 14** = Task 4, *imagined* both fists vs. both feet.

| Runs | Task | Real / imagined | T1 | T2 |
|---|---|---|---|---|
| 1, 2 | Baseline (eyes open/closed) | – | – | – |
| 3, 7, 11 | Task 1 | real | left fist | right fist |
| 4, 8, 12 | Task 2 | **imagined** | left fist | right fist |
| 5, 9, 13 | Task 3 | real | both fists | both feet |
| **6, 10, 14** | **Task 4** | **imagined** | **both fists** | **both feet** |

* **Labels:** the labels are stored as annotations in each EDF file: T0 = rest, T1 = fists, T2 = feet. Each run has 30 markers, about 15 of them imagery trials, so each subject has **about 45 labeled trials**. The notebook maps T1 → 0 (fists) and T2 → 1 (feet) and drops rest.
* **Other task:** to classify left vs. right fist instead, set `RUNS = [4, 8, 12]`.

## 4. Pipeline in the notebook
1. **Loading:** `mne.datasets.eegbci.load_data`, then the three runs are concatenated.
2. **Filtering:** `mne.filter.filter_data`, band-pass **8–30 Hz**.
   * 8–13 Hz = mu rhythm, 13–30 Hz = beta rhythm. Over the motor cortex, their power drops when a movement is imagined (event-related desynchronization, ERD).
   * Below 8 Hz there are mostly drifts and eye artifacts; above 30 Hz mostly muscle activity and line noise. 4–40 Hz is a common wider alternative.
3. **Epoching:** 0–4 s after each cue, which gives 640 samples. Data is converted to µV.
4. **Standardization:** per channel, using mean/std of the **training fold only**, so nothing leaks from the test data.
5. **Splitting:** stratified **5-fold CV per subject**. Inside each training fold, 20 % is held out as validation data for early stopping.
6. **Training:** Adam, cross-entropy, batch 16, up to 200 epochs, early stopping with patience 40 on validation loss.
7. **Tuning:** grid over lr ∈ {1e-3, 3e-4} × dropout ∈ {0.25, 0.5}, scored by validation accuracy on subjects 1–3.
8. **Evaluation:** test accuracy for each subject and fold. Both models use identical folds, so results can be compared pairwise.
9. **Plots:** box plot with paired lines and per-subject bars, learning curves, confusion matrices.
10. **Statistics:**
   * binomial test per subject against chance (with 45 trials, ≥ 29 correct ≈ 64 % is needed for p < .05),
   * Wilcoxon test of the group against 0.5,
   * paired Wilcoxon test, EEGNet vs. Shallow ConvNet over subjects.

## 5. The two models
### EEGNet (Lawhern et al., 2018), EEGNet-8,2, about 2.9 k parameters
EEGNet is a compact CNN for any EEG paradigm. It learns the steps of Filter-Bank CSP end to end:
1. **Temporal conv:** 8 filters with kernel 80 (= sfreq/2). These act as learned band-pass filters (e.g. mu, beta). Then BatchNorm.
2. **Depthwise spatial conv:** D = 2 filters over all 64 electrodes for each temporal filter, which gives 16 "virtual channels". Max-norm 1, BN, ELU, AvgPool 4, Dropout. Each spatial filter belongs to one frequency band, so its weights can be plotted as a scalp map.
3. **Separable conv:** depthwise temporal conv (kernel 16), then pointwise 1×1 → 16 maps. BN, ELU, AvgPool 8, Dropout.
4. Flatten (16 × 20) → Dense (max-norm 0.25) → softmax.

Input/output shapes in this project: 64 × 640 → 8 × 64 × 640 → 16 × 1 × 160 → 16 × 1 × 20 → 2 classes.

### Shallow ConvNet (Schirrmeister et al., 2017)
1. Temporal conv (40 filters, kernel 25), then a spatial conv over all channels, with no nonlinearity in between.
2. BatchNorm → **square → AvgPool(75, stride 15) → log**. This is exactly log band power, the FBCSP feature.
3. Dropout 0.5 → Dense → softmax.

### Similarities / differences (assignment part 4)
| # | Characteristic | EEGNet | Shallow ConvNet | |
|---|---|---|---|---|
| 1 | End-to-end on raw EEG | yes | yes | similar |
| 2 | Temporal → spatial factorization (FBCSP-inspired) | yes | yes | similar |
| 3 | Shallow / compact | 2 conv blocks | 1 conv block | similar |
| 4 | Spatial conv | depthwise (one per band) | full (mixes all bands) | different |
| 5 | Nonlinearity / feature | ELU, generic features | square → mean → log = log band power | different |
| 6 | Parameters | ~2.9 k | ~106 k | different |
| 7 | Extra block | separable conv | none | different |
| 8 | Regularization | BN, 2× dropout, max-norm | BN, 1× dropout | partly similar |
| 9 | Pooling | strong (×32) | overlapping (75 / 15) | different |
| 10 | Design goal | general, any paradigm | oscillatory / band-power decoding | different |
| 11 | Interpretability | filters ≈ bands and scalp maps | log-power feature directly interpretable | similar |

## 6. Compute notes
* **This cloud container:** 4 CPU cores, **no GPU**. The full run takes over 1 hour.
* **GPU:** the notebook uses a GPU automatically when one is available (`DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'`).
* **On your RTX 3050 (4 GB):** expected about 15–30 min, or about 8–15 min with the faster settings below. Memory is no issue (< 1 GB). The speedup is only about 3–5× because the models and batches are tiny.
* **Faster settings (any machine):**
  * `MAX_EPOCHS, PATIENCE = 100, 20`,
  * a smaller tuning grid, or skip tuning and set `best_hp` by hand,
  * `SUBJECTS = list(range(1, 6))` while experimenting.
* **Google Colab:** a T4 GPU runtime also works; only `!pip install mne` is needed. Free Colab without a GPU (2 CPU cores) would be slower than the cloud container.

## 7. Local setup (Windows + RTX 3050)
Check the driver; this should show the GPU and a CUDA version:
```bash
nvidia-smi
```
Create a virtual environment:
```bash
python -m venv eeg-env
```
Activate it:
```bash
eeg-env\Scripts\activate
```
Install PyTorch with CUDA (get the exact command from pytorch.org → Get Started):
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu124
```
Install the other libraries:
```bash
pip install mne scikit-learn scipy matplotlib seaborn pandas jupyter
```
Check that PyTorch sees the GPU; it should print True and the 3050:
```bash
python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```
Get the notebook:
```bash
git clone -b claude/beautiful-cerf-pf1bay https://github.com/danishtagar/danishtagar.git
```
Then `cd danishtagar`, run `jupyter notebook`, and choose **Run All**. The data downloads to `data/` automatically on the first run.

If `cuda.is_available()` is False, update the NVIDIA driver or reinstall the CUDA build of PyTorch.

**Letting Claude do the setup:** in the Claude desktop app, go to *Settings → Claude Code → Remote Control* and add a folder, so the cloud session can connect. Or run `claude remote-control` in the project folder.

## 8. Results (10 subjects, 5-fold CV)
| Subject | EEGNet | Shallow ConvNet |
|---|---|---|
| 1 | 0.867 | 0.778 |
| 2 | 0.867 | 0.911 |
| 3 | 0.511 | 0.489 |
| 4 | 0.800 | 0.711 |
| 5 | 0.400 | 0.467 |
| 6 | 0.467 | 0.556 |
| 7 | 0.889 | 0.711 |
| 8 | 0.956 | 0.800 |
| 9 | 0.511 | 0.511 |
| 10 | 0.822 | 0.622 |
| **Mean ± SD** | **0.709 ± 0.210** | **0.656 ± 0.150** |

* **Tuned hyperparameters:**
  * EEGNet: lr 1e-3, dropout 0.25
  * Shallow ConvNet: lr 3e-4, dropout 0.5
* **Above chance:** both models at group level (Wilcoxon vs 0.5: p = .019 EEGNet, p = .007 Shallow). Per subject (binomial test): 6/10 subjects (EEGNet) and 5/10 (Shallow).
* **EEGNet vs. Shallow ConvNet:** +5.3 pp in favour of EEGNet, **not significant** (paired Wilcoxon, p = .19).
* **Subjects:** S3, S5, S6 and S9 are at chance with both models ("BCI inefficiency"). The subject matters more than the model.
* **Learning curves:** Shallow ConvNet overfits within ~10 epochs. EEGNet learns more slowly and reaches lower validation loss.
* **Confusion matrices:** EEGNet is balanced (70 / 72 %). Shallow ConvNet is biased towards "fists" (feet only 58 % correct).
* **Figures:** in `figures/`.

## 9. Next steps
1. Optional: re-run on the RTX 3050 with several seeds per fold.
2. Optional: try 4–40 Hz, left vs. right fist (runs 4/8/12), more subjects, nested CV.
