# TRELLIS Provider Reference

## Provider Identities and Live Limits

- `trellis1`: Space `trellis-community/TRELLIS` (`https://trellis-community-trellis.hf.space`).
  Supports single image, multi-view (`--multi-image`), 120-frame/15 FPS preview
  video, GLB extraction and optional `.ply` Gaussian extraction.
- `trellis2`: Space `microsoft/TRELLIS.2` (`https://microsoft-trellis-2.hf.space`).
  Single-image PBR generation (live defaults: resolution `1024`, decimation
  `300000`, texture `2048`). **Does not** expose multi-image input, Gaussian
  extraction or existing-mesh retexturing on the hosted Space.
- Inspect current endpoint schemas via `--provider NAME --probe` (or
  `curl -fsSL <host>/gradio_api/info`).

## Endpoint & Protocol Caveats

- **v1 hidden tab state**: `trellis1` keeps a hidden `is_multiimage` state set
  by UI tab selection. Programmatic runs must call `/start_session`, then the
  no-argument `/lambda_1` (multi-image) or `/lambda` (single-image) tab-select
  endpoint before `/generate_and_extract_glb`.
- **MCP caveat**: The Space advertises `mcp_server=True`, but dynamic HF MCP
  exposes only `TRELLIS_start_session` and fails direct calls with HTTP 404.
  Use the registered Gradio client, not MCP.
- **PBR audit**: `--pbr-required` permits only `trellis2` and inspects the
  downloaded GLB v2 JSON chunk for `baseColorTexture` and
  `metallicRoughnessTexture` on every material (normal/occlusion/emissive are
  reported when present, not guaranteed by the model card).
- **ZeroGPU quota & work-order states**: Endpoints hold a 120s ZeroGPU
  reservation; anonymous calls frequently hit quota before inference and need
  an authenticated HF token (`--check-token` / `--setup-token`). Both adapters
  target free ZeroGPU Spaces with no paid escalation: quota refusals map to
  `waiting_for_quota`; cold starts/outages map to `waiting_for_provider`.
