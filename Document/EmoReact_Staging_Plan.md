# EmoReact Staging Plan

## Why this exists

EmoReact is the next public dataset to prepare for SomaMind because it is the closest open child-video benchmark for multimodal temporal emotion modeling.

Official and secondary sources describe it as:

- children aged 4-14
- 1,102 short audiovisual clips
- 17 affective states
- training/validation/test split of 432 / 303 / 367 clips
- clip lengths roughly 2.84 to 21.19 seconds

It is useful for:

- child face detection robustness
- temporal window feature extraction
- pose/face late fusion
- sequence modeling baselines such as LSTM, BiLSTM-Attn, and TCN

It is not useful as direct SomaMind psychological ground truth.

## Immediate goal

Prepare the workspace so that when access is granted we can:

1. register the dataset
2. ingest clip metadata
3. extract face and pose features
4. map labels into the public namespace only

## Workspace

```text
data/mvp/public/staging/emoreact/
  README.md
  access_request.md
  manifest.csv
  splits.csv
  labels.csv
  derived/
  quality_reports/
```

## Field mapping

### manifest.csv

```csv
asset_id,dataset_id,public_subject_id,clip_id,split,media_type,source_path,duration_sec,fps,width,height,access_status,license_status,notes
```

### labels.csv

```csv
asset_id,label_namespace,label_name,label_value,start_sec,end_sec,annotator,source_label,notes
```

### splits.csv

```csv
asset_id,split,subset_source,notes
```

## Training target

### Phase 1

- child face detection rate
- frame quality filtering
- temporal window generation
- baseline multimodal classification

### Phase 2

- face + pose fusion
- sequence classification
- attention or TCN comparison

### Phase 3

- compare public-clip features against SomaMind internal samples
- do not merge label spaces

## Acceptance gate

Do not move EmoReact into active ingestion unless:

- access method is documented
- license or EULA is recorded
- clip split is preserved
- label namespace is preserved
- no public emotion label is written into SomaMind psychological score fields

