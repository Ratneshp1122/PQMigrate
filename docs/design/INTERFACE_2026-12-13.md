# Interface update - 13 December 2026

## Visual direction
Warm ivory (#f3efe5), deep olive (#283d31), sage, walnut and restrained brass. Serif editorial headings, thin technical rules, figure numbers and a quiet mid-century engineering style. No external typefaces, image assets or 3D runtime dependencies.

## Routes
- `/`: public introduction and scroll-driven explanation.
- `/overview`: authenticated analysis overview.
- `/scans`: analysis history.
- `/scans/new`: source selection and asynchronous scan submission.
- `/scans/:id`: findings, source evidence, decision trace and report exports.

## Interaction
The walkthrough uses a continuous perspective camera rendered to Canvas, rather than separate exploded cards. Scrolling drives a camera path through a source-code panel, the highlighted call, a semantic role, a simplified RSA construction, a binary corridor, and a migration agent in lattice-inspired geometry. The agent changes the proposed interface label before the camera reaches a reviewable proposal. Signature and key-transport tracks use different source examples, construction labels and proposed targets.

The geometry is an illustration, not a cryptographic execution or a Hilbert-space encryption construction. The signature direction is ML-DSA/SLH-DSA assessment; the transport direction is ML-KEM with authenticated encryption and protocol review. The scene does not apply a patch. Depth, chapter navigation, ambient-motion pause and static reduced-motion chapter content are provided.

Narrow-screen layouts stack the hero and model. Reduced-motion preferences disable animated transitions and expose all four chapter descriptions as static content. Keyboard focus and semantic form labels are included. Main workspace routes load lazily so the public introduction does not download the charting bundle on initial load.

The returning-session check uses token expiry only for navigation; API authentication remains authoritative. Expired sessions return to sign-in. Authentication errors remain visible in the form.

## Verification
- TypeScript and production frontend builds passed locally and in Docker.
- Browser checked the continuous source-code zoom, RSA construction, binary tunnel, agent-driven interface change, lattice/proposal scene, both example tracks and narrow-screen framing. The prior sign-in, real overview, filtering and source-evidence checks remain recorded above.
- Real Paramiko replay through the frontend proxy: 70 files, 23 findings, zero errors; actual SSE and JSON/SARIF/CBOM exports passed.
- Initial entry bundle is approximately 189 kB before compression; dashboard/chart code is loaded separately. This is a build-size observation, not a measured performance benchmark.
- Scanner, planner and stored reports were not changed by this interface update.

Local preview: http://127.0.0.1:5174/ . The complete existing microservices stack remains in use. See ../LIVE_DASHBOARD_RUNBOOK.md for startup and reproduction.
