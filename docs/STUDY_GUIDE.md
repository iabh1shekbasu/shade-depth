# SHADE study guide

Shadows, Heuristics and Depth Estimation

The models receive images. Blender geometry supplies the reference for evaluation. Each section explains what a score means and which comparisons support it.

## 1. Do cast shadows change predicted depth?

11 depth models   /   12 rooms   /   9 lighting conditions

![Experiment 1 results](readme/fig_exp1_light.png)

### What we changed

We fixed the lighting within each condition. On each of five viewing rays, the ball started on the floor and then rose toward the camera through four positions. We shrank the ball so its centre and radius stayed fixed in the image along that ray. This gives 12 × 9 × 5 × 5 = 2,700 images, plus 60 backgrounds.

### How we scored it

For each image we read the median calibrated depth inside the ball. We used the 20 elevated poses per room. We plotted predicted ball offset against the matching shadow offset, using the same floor reference and the same horizontal coordinates with the shadow on and off. The difference between slopes measures sensitivity.

### What we found

All 11 models responded to the shadow. For Depth Anything V2 Large the mean slope fell from 0.955 to 0.716. The model kept about 75% of its response. Other cues, including shading, could explain some of the remainder.

### What to remember

Separate ordering check: four elevated positions give six pairs per ray. Across 12 rooms and five rays, DA-V2-Large ordered 348 of 360 pairs correctly without shadows and 360 with them. This tests which ball is nearer. It does not score exact metres.

## 2. Do contact shadows help with distance?

11 depth models   /   4 corridors   /   2 shadow conditions

![Experiment 2 results](readme/fig_exp2_light.png)

### What we changed

The farther sphere was physically larger. Both spheres covered almost the same number of pixels. We rendered the same pair with and without contact shadows in each corridor. The two sphere surfaces were about 3.282 m and 6.239 m from the camera.

### How we scored it

We divided predicted far depth by predicted near depth. Four models supplied metres. For seven others, we used known background geometry after inference to calibrate the map, excluding the spheres and a margin. Every model saw RGB alone.

### What we found

The true ratio was 1.901. The closer the predicted ratio is to this value, the smaller the error. Adding shadows reduced mean absolute ratio error for all 11 models and improved 40 of the 44 model and corridor combinations.

### What to remember

Recovery = 100 × (predicted ratio - 1) / 0.901. A score of 100% means correct separation. Above 100% means the predicted separation was too large. DA-V2-Large went from 39.1% to 102.6%.

## 3. Can a dent look like a bump?

18 models and variants   /   40 reliefs   /   24 light directions

![Experiment 3 results](readme/fig_exp3_light.png)

### What we changed

Four materials (sand, plaster, mud and snow) each had five shapes (left and right footprints plus small, medium and large craters). We made a raised and a recessed version of each. That gives 4 × 5 × 2 = 40 scenes. The lighting sweep sampled 24 directions at each of three elevations. The reported overhead curve uses 35 degrees.

### How we scored it

For depth outputs, compare the shape with the surrounding surface after removing its tilt. For surface normals, use the direction of surface tilt. A flip means this bump or dent judgment reverses. We rotated overhead images by 180 degrees. For angled views we kept the image upright and switched between front and back lighting.

### What we found

Of 18 models, 13 passed the convex sphere check. Across ten passing base models the mean flip rate was 48.6% overhead, 21.3% for the angled crop and 20.5% for the full angled view. A low flip rate alone cannot show that the model read the shape correctly.

### What to remember

The photo study used 10,000 training steps and three seeds per size. The footprint test used Small at 10,000, Base at 6,000 and Large at 4,500 steps. Only Large flipped less after training (80% to 62.5%). Training duration also varied, so size alone cannot explain the difference.

## 4. Can moving light make a still ball move?

14 models   /   24 layouts   /   16 frames per clip

![Experiment 4 results](readme/fig_exp4_light.png)

### What we changed

We moved the sun while holding the ball and camera still. We ran the test on a bare floor and with three fixed poles whose shadows also moved. A third clip moved the ball under fixed lighting. We evaluated each clip in both its original and mirrored orientation.

### How we scored it

We measured first-to-last change in log predicted depth, scaled it by the motion implied by the shadow and normalized it by the model’s response to real motion. We averaged the two orientations within each layout. A stationary ball should give zero drift.

### What we found

With poles, the three video models averaged 20.4% absolute drift and the eleven image models averaged 30.9%. The difference was 10.5 percentage points. The signed averages were similar because errors in opposite directions can cancel.

### What to remember

Positive means the inferred motion followed the shadow. Negative means the model saw motion in the opposite direction. Both count as error here. The group comparison describes these tested models and layouts.

## 5. Which cue wins when size and shadow disagree?

14 models   /   52 layouts   /   4 environments

![Experiment 5 results](readme/fig_exp5_light.png)

### What we changed

The ball moved away and rose in the image. Its apparent size could grow, stay constant or shrink. A receding shadow suggests motion away, while a growing image suggests approach. We varied shadow visibility and size change independently in rooms (20 layouts), on lawns (12), on planks (12) and on cobblestones (8).

### How we scored it

Four shadow strengths × five size changes give 20 clips. Add one real-motion calibration, then mirror all 21. That gives 42 clips per layout, 2,184 clips in total and 34,944 frames. Shadow strength changes how visible the shadow is. It does not set the speed of the shadow.

### How to read the baseline

We measured the change in estimated camera range from first to last frame and normalized it using the fixed-radius moving ball. The baseline has no shadow and constant image size. The ball still rises in the image. Subtract this baseline to measure the separate effects of a visible shadow and growth.

### What to remember

In all 14 models the shadow increased predicted motion away and growth reduced it. The shadow effect varied significantly across environments for 12 models. A negative growth effect can weaken predicted recession without reversing it.
