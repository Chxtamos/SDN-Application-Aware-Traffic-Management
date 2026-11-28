# Presentation

Final submission deliverables for the 12-15 minute presentation (Issue #18):

- **Slides**: presentation/CPE494_SDN_Slides.pdf (19 landscape slides).
  Source: presentation/slides.md; regenerate with python3 -B presentation/generate_slides_pdf.py.
- **Video script**: presentation/video_script.md (word-for-word narration timed to ~13:30 with demo steps).
- **Presentation video (MP4)**: recorded by the team from the slides + narration; add to the final ZIP
  under presentation/video/. The script provides the exact talking points and recording checklist.
- **Final ZIP**: presentation/SDN_Topic1_Submission.zip (source, report, slides, evidence).

All three members participate in the recorded presentation (problem, architecture, decisions,
working demo and experimental results).

## Deliverable ZIP contents
- README.md, PROJECT_PLAN.md
- docs/ (requirements, architecture, topology, security policy, QoS, diagrams)
- controller/ (Ryu controller + README)
- network/ (topology, QoS runtime, connectivity/ACL/adaptive tests)
- traffic/ (workload generators)
- experiments/ (harness, eval_issue15 runner, analyze_issue16, integration, evidence issue11..issue16)
- report/ (final report PDF + source + generator)
- presentation/ (this README, slides.md, slides PDF, video script, video/, submission ZIP)
- tests/ (unit tests)

Regenerate whenever evidence or the report changes. See experiments/README.md for the live harness.