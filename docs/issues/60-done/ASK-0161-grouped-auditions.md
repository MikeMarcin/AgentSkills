---
schema: implement-rfc.card.v1
id: ASK-0161
title: Group audition alternatives by cue
status: "Done"
rfcs: []
depends_on: []
metadata: {"reservation":"docs/issues/_reservations/ASK-0161--ASK-0161--938f59e1e12a.json","strategy":"direct"}
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"9cd8c1268c3dfcce2c4e97405cb45a8e7cf09a4c","evidence":{"kind":"command","detail":"Read acquire-audio and attended-review guidance and generated the cue_audition.py v3 manifest. Both labeled players and options rendered on one question in Chrome."}},{"criterion":"AC2","outcome":"pass","revision":"9cd8c1268c3dfcce2c4e97405cb45a8e7cf09a4c","evidence":{"kind":"command","detail":"skill_evals.py check passed for 22 skills and 156 cases. test_cue_selection_and_independent_sound_feedback imported one selected option and preserved its label."}},{"criterion":"AC3","outcome":"pass","revision":"9cd8c1268c3dfcce2c4e97405cb45a8e7cf09a4c","evidence":{"kind":"command","detail":"Node review_page.test.js denied and cancelled mock microphone requests. Chrome fake capture on loopback survived reload, handback and sound-examples extraction without a decision. Offline export/import recovered a WAV with the menu choice."}}]
---

# Group audition alternatives by cue

- AC1. Guide producers to put competing clips and their labels in a single
  question per cue, preserving single-clip review and exact approval scope.
- AC2. Exercise real selection intake and update the relevant evaluation.
- AC3. Support recording a mouth-made sound as optional feedback with
  preview, explicit attachment, discard and playback. Verify handback,
  isolation and permission failure without accessing a real microphone.
