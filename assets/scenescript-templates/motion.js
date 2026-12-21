'use strict';

const tracks = __TRACKS__;
const blink = __BLINK__;
const props = __PROPS__;
let nextBlink = 1.55;
let doubleBlink = false;
let ready = false;

export function applyUserProperties(changed) {
    for (const key in props) {
        if (changed.hasOwnProperty(key)) props[key] = changed[key];
    }
}

export function init(value) {
    ready = true;
    for (const track of tracks) {
        const layer = thisScene.getLayer(track.id);
        if (!layer) {
            ready = false;
            return value;
        }
        track.layer = layer;
        track.position = layer.origin;
        track.rotation = layer.angles;
        track.size = layer.scale;
        track.startX = track.position.x;
        track.startY = track.position.y;
        track.startZ = track.rotation.z;
        track.scaleX = track.size.x;
        track.scaleY = track.size.y;
    }
    return value;
}

function eyeFrame(dt) {
    if (!props.eyeblink) return 'open';
    nextBlink -= dt;
    if (nextBlink > 0) return 'open';
    const time = -nextBlink;
    if (time < blink.down) return blink.half ? 'half' : 'closed';
    if (time < blink.down + blink.shut) return 'closed';
    if (time < blink.down + blink.shut + blink.up) return blink.half ? 'half' : 'open';
    doubleBlink = !doubleBlink && Math.random() < 0.10;
    nextBlink = doubleBlink ? 0.15 : blink.gap * (0.72 + Math.random() * 0.66);
    return 'open';
}

export function update(value) {
    if (!ready) return value;
    const dt = Math.min(0.1, Math.max(0, engine.frametime));
    const eyes = eyeFrame(dt);
    for (let index = 0; index < tracks.length; index++) {
        const track = tracks[index];
        const layer = track.layer;
        if (track.eye && track.state !== eyes) {
            layer.visible = track.motion === eyes;
            track.state = eyes;
        }
        const parent = track.parent < 0 ? null : tracks[track.parent];
        const gain = track.control ? props[track.control] / 100 : 1;
        track.phase = (track.phase + dt / track.period) % 1;
        const angle = Math.PI * 2 * track.phase;
        let wave = Math.sin(angle);
        if (track.motion === 'hair') wave = 0.78 * wave + 0.22 * Math.sin(2 * angle - 0.45);
        const tilt = track.degrees * gain * wave;
        track.angle = tilt + (parent ? parent.angle : 0);
        track.scale = (1 + (0.5 - 0.5 * Math.cos(angle)) * track.zoom * gain) * (parent ? parent.scale : 1);
        const radians = track.angle * Math.PI / 180;
        track.cosine = Math.cos(radians) * track.scale;
        track.sine = Math.sin(radians) * track.scale;
        let anchorX = track.px;
        let anchorY = track.py;
        if (parent) {
            anchorX = parent.tx + parent.cosine * track.px - parent.sine * track.py;
            anchorY = parent.ty + parent.sine * track.px + parent.cosine * track.py;
        }
        if (track.motion === 'drift') {
            anchorX += track.lift * gain * Math.cos(angle) * 0.58;
            layer.alpha = 0.77 + 0.20 * Math.min(gain, 1) * Math.sin(2 * angle);
        }
        track.tx = anchorX - track.cosine * track.px + track.sine * track.py;
        track.ty = anchorY - track.sine * track.px - track.cosine * track.py + track.lift * gain * wave;
        if (track.fixed) continue;
        track.position.x = track.tx + track.cosine * track.startX - track.sine * track.startY;
        track.position.y = track.ty + track.sine * track.startX + track.cosine * track.startY;
        track.rotation.z = track.startZ + track.angle;
        track.size.x = track.scaleX * track.scale;
        track.size.y = track.scaleY * track.scale;
        layer.origin = track.position;
        layer.angles = track.rotation;
        layer.scale = track.size;
    }
    return value;
}
