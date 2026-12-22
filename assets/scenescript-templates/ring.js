'use strict';

const config = __CONFIG__;
const props = config.defaults;
const resolution = config.bands === 64 ? engine.AUDIO_RESOLUTION_64 :
    (config.bands === 32 ? engine.AUDIO_RESOLUTION_32 : engine.AUDIO_RESOLUTION_16);
const buffers = engine.registerAudioBuffers(resolution);
const bars = [];
const waves = [];
const labels = {};
let active = false;
let clockWait = 0;
let mediaWait = 0;
let title = '';
let artist = '';
let enabled = true;
let state = -1;
let duration = 0;
let position = 0;
let pressed = false;
let nextWave = 0;

export function applyUserProperties(changed) {
    for (const name in props) {
        if (changed.hasOwnProperty(name)) props[name] = changed[name];
    }
    mediaWait = clockWait = 0;
}

export function init(value) {
    bars.length = waves.length = 0;
    for (const name of ['clock','date','title','artist','panel']) {
        labels[name] = thisScene.getLayer('ring_' + name);
    }
    for (let index = 0; index < config.bands; index++) {
        const along = (index + .5) / config.bands;
        const edge = config.heart ? Math.min(1, along*13, .43+(1-along)*11) : 1;
        for (const side of ['l','r']) {
            const layer = thisScene.getLayer('ring_' + side + index);
            bars.push({layer, scale:layer.scale, edge, side, band:config.bands-1-index, energy:0});
        }
    }
    for (let index = 0; index < 4; index++) {
        const layer = thisScene.getLayer('ring_wave' + index);
        waves.push({layer, scale:layer.scale, age:2});
    }
    return props.ring_enabled;
}

function music(dt) {
    const gain = props.ring_enabled ? props.ring_gain*.01 : 0;
    if (!gain && !active) return;
    const attack = 1-Math.exp(-dt*28);
    const release = 1-Math.exp(-dt*6);
    let leftPeak = 0;
    let rightPeak = 0;
    for (let index = 0; index < config.bands; index++) {
        leftPeak = Math.max(leftPeak, buffers.left[index]);
        rightPeak = Math.max(rightPeak, buffers.right[index]);
    }
    active = false;
    for (const bar of bars) {
        const channel = bar.side === 'l' ? buffers.left : buffers.right;
        const peak = bar.side === 'l' ? leftPeak : rightPeak;
        const band = bar.band;
        const level = .66*channel[band]+.17*channel[Math.max(0,band-1)]
                    + .17*channel[Math.min(config.bands-1,band+1)];
        const response = gain*(Math.max(0,level-.0012)*(5+5*band/config.bands)+Math.max(0,peak-.003)*.29);
        const target = response/(1+response);
        bar.energy = gain ? bar.energy+(target-bar.energy)*(target>bar.energy ? attack : release) : 0;
        const length = bar.energy*bar.edge;
        const visible = length > .013;
        if (bar.layer.visible !== visible) bar.layer.visible = visible;
        if (visible) {
            active = true;
            bar.scale.y = config.unit*(.04+length);
            bar.layer.scale = bar.scale;
            bar.layer.alpha = Math.min(1,.17+length*2.9);
        } else if (target === 0) bar.energy = 0;
    }
}

function text(name, value) {
    const layer = labels[name];
    if (value && layer.text !== value) layer.text = value;
    if (layer.visible !== !!value) layer.visible = !!value;
}

function two(number) {
    return (number < 10 ? '0' : '') + number;
}

function stamp(total) {
    return Math.floor(total/60) + ':' + two(Math.floor(total%60));
}

function clean(value) {
    return String(value || '').replace(/[\r\n\t]+/g,' ').trim().slice(0,256);
}

export function mediaStatusChanged(event) {
    enabled = event.enabled;
    if (!enabled) {
        state = -1;
        title = artist = '';
        position = duration = 0;
    }
    mediaWait = 0;
}

export function mediaPropertiesChanged(event) {
    const next = clean(event.title);
    const credit = clean(event.artist || event.albumArtist || event.subTitle || event.albumTitle);
    if (title && (title !== next || artist !== credit)) position = duration = 0;
    title = next;
    artist = credit;
    mediaWait = 0;
}

export function mediaPlaybackChanged(event) {
    state = event.state;
    if (state === 0) {
        title = artist = '';
        position = duration = 0;
    }
    mediaWait = 0;
}

export function mediaTimelineChanged(event) {
    duration = Math.max(0,Number(event.duration)||0);
    position = Math.min(duration,Math.max(0,Number(event.position)||0));
    mediaWait = 0;
}

function captions(dt) {
    clockWait -= dt;
    if (clockWait <= 0) {
        clockWait = .5;
        const now = new Date();
        text('clock',props.ring_clock ? two(now.getHours()) + ':' + two(now.getMinutes()) : '');
        text('date',props.ring_clock ? two(now.getMonth()+1) + ' / ' + two(now.getDate()) : '');
    }
    mediaWait -= dt;
    if (state === 1 && duration > 0) position = Math.min(duration,position+dt);
    if (mediaWait > 0) return;
    mediaWait = .25;
    const show = props.ring_media && enabled && state !== 0 && title;
    if (labels.panel.visible !== !!show) labels.panel.visible = !!show;
    const info = [];
    if (state === 2) info.push('II');
    if (duration > 0) info.push(stamp(position) + ' / ' + stamp(duration));
    if (artist) info.push(artist);
    text('title',show ? title : '');
    text('artist',show ? info.join('   ·   ') : '');
}

function clicks(dt) {
    const down = input.cursorLeftDown;
    if (down && !pressed && props.ring_ripples) {
        const point = input.cursorWorldPosition;
        if (point.x >= 0 && point.y >= 0 && point.x <= config.width && point.y <= config.height) {
            const wave = waves[nextWave];
            nextWave = (nextWave+1)%waves.length;
            wave.age = 0;
            wave.layer.origin = new Vec3(point.x,point.y,0);
            wave.layer.visible = true;
        }
    }
    pressed = down;
    for (const wave of waves) {
        if (wave.age >= 1) continue;
        wave.age = props.ring_ripples ? Math.min(1,wave.age+dt/1.15) : 1;
        wave.scale.x = wave.scale.y = config.unit*(1.03-Math.pow(1-wave.age,2));
        wave.layer.scale = wave.scale;
        wave.layer.alpha = 1-wave.age;
        if (wave.age === 1) wave.layer.visible = false;
    }
}

export function update(value) {
    const dt = Math.min(.1,Math.max(0,engine.frametime));
    music(dt);
    captions(dt);
    clicks(dt);
    return props.ring_enabled;
}
