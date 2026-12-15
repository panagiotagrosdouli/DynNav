# Independent C01 external-map verification

The Magazino-derived published map workflow retains the existing pinned raster and metadata, frozen production C++ search, 64 draws per resolution and six repeats per mode. A separate Python BFS now verifies every query's distance, including disconnected cases, independently of native search/BFS. Oracle execution is outside measured latency. Native input, model, query protocol and timing rows are unchanged. The real-map report stores the independent distance per query.

The ROS planning-only geometry rejects corrupt occupancy before integer conversion, skips inflation shifts outside tiny maps and rejects out-of-bounds returned path cells. The source-replay workflow now retains the original model checkpoints and report even when comparison fails. Synthetic controls are software checks, not recorded evidence.

Existing four-site synthesis remains unchanged: cheap controls have lower expansions than reported learned variants at each site. No superiority or physical robot trial is claimed. New real-map runs and artifacts require verification at the new revision.