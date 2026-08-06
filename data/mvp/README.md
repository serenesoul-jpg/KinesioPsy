# SomaMind Data MVP

This folder is the working area for the minimum viable dataset.

## What belongs here

- `templates/`: CSV and JSON templates for new samples
- `manifests/`: smoke-test and training sample manifests
- `quality_reports/`: per-video quality checks
- `annotations/`: phase and behavior labels
- `labels/`: scale scores and expert ratings

## Current status

- One smoke-test MP4 has already been validated through the pipeline
- It is `smoke_test_only`
- It is not eligible for training yet

## Required files for training data

- `subjects.csv`
- `sessions.csv`
- `phase_annotations.csv`
- `behavior_annotations.csv`
- `scale_scores.csv`
- `expert_ratings.csv`
- `quality_report.json`

## Minimum acceptance rule

A sample can enter training only if it has:

- `subject_id`
- consent status
- video metadata
- phase annotations
- behavior annotations
- at least one psychological label source
- a quality report that passes the threshold

