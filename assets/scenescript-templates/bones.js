'use strict';

const tracks = __TRACKS__;
const active = [];
export function init() {
    active.length = 0;
    if (!thisLayer.getBoneCount || thisLayer.getBoneCount() === 0) return;
    for (const track of tracks) {
        const index = thisLayer.getBoneIndex(track.name);
        if (index < 0 || index >= thisLayer.getBoneCount()) continue;
        const angles = thisLayer.getLocalBoneAngles(index);
        active.push({index, angles, rest: angles.z, phase: track.phase,
                     amplitude: track.degrees * Math.PI / 180, period: track.period});
    }
}
export function update(value) {
    const elapsed = Math.min(0.1, Math.max(engine.frametime, 0));
    for (const bone of active) {
        bone.phase = (bone.phase + elapsed / bone.period) % 1;
        bone.angles.z = bone.rest + bone.amplitude * Math.sin(2 * Math.PI * bone.phase);
        thisLayer.setLocalBoneAngles(bone.index, bone.angles);
    }
    return value;
}
