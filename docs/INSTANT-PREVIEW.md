# 0.3 experimental — same-process preview

The existing Play action remains unchanged: full standalone runtime through a manual app restart. Do not present this experimental preview as equivalent to Play.

New Project > Previa instantanea (experimental): save the current scene first. The editor loads a fresh PackedScene into a separate SubViewport and uses a CanvasLayer overlay with a Voltar ao editor button. It does not change Engine editor_hint, scripting, input map, autoloads or engine lifecycle. It rejects attached scripts, unresolved placeholders and large/deep scene hierarchies. Input forwarding is disabled. No full physics, script, audio, debugger, game lifecycle or FPS guarantees. Intended for simple 2D/3D scene visualization and to test allocation/cleanup without restarting.

Test on a copy of a simple scene with a Camera3D and light (or a 2D scene): save, open preview, return, repeat 10 times, verify original scene remains editable and memory returns near baseline. Verify scripted scenes are refused and normal Play still launches the real runtime. Build and device tests pending. Next milestone: investigate separate runtime state, scene/input lifecycle and script execution; no full in-process restart is attempted in this build.
