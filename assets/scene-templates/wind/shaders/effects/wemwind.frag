#include "common.h"
uniform sampler2D g_Texture0; // {"hidden":true}
uniform sampler2D g_Texture1; // {"label":"Weight and delay","default":"util/black"}
uniform float g_Time;
uniform float g_Gain; // {"material":"gain","label":"Wind (%)","default":100,"range":[0,200]}
uniform float g_Span; // {"material":"span","label":"Distance (UV)","default":0.006,"range":[-0.1,0.1]}
uniform float g_Cycle; // {"material":"cycle","label":"Period (s)","default":4,"range":[0.3,120]}
uniform float g_Shift; // {"material":"shift","label":"Phase","default":0,"range":[-1,1]}
varying vec2 v_TexCoord;

void main() {
    vec2 field = texSample2D(g_Texture1, v_TexCoord).rg;
    float angle = 6.2831853 * (g_Shift + g_Time / max(0.3, g_Cycle)) - field.g * 1.3;
    float offset = 0.01 * g_Gain * g_Span * field.r * (0.8 * sin(angle) + 0.2 * sin(angle * 2.0));
    vec2 coord = saturate(v_TexCoord - vec2(offset, 0.0));
    gl_FragColor = texSample2D(g_Texture0, coord);
}
