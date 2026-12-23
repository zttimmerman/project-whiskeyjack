shader_type spatial;
// The scripted set's fire (crypt_flame*.glb): the painted tongues, unshaded, swaying more towards their tips and
// stretching as they burn. Each fire starts at its own phase, taken from where it stands.
render_mode unshaded, shadows_disabled, fog_disabled;

uniform sampler2D albedo_texture : source_color, filter_linear_mipmap;
uniform float height = 0.66;
uniform float sway = 0.07;

void vertex() {
	float phase = dot(NODE_POSITION_WORLD, vec3(3.1, 1.7, 5.3)) + VERTEX.x * 6.0;
	float up = clamp(VERTEX.y / height, 0.0, 1.0);
	float lick = up * up;
	VERTEX.x += sway * lick * (sin(TIME * 5.3 + phase + up * 4.0) + 0.5 * sin(TIME * 11.7 + phase * 2.0 + up * 7.0));
	VERTEX.z += sway * lick * (sin(TIME * 4.1 + phase * 1.6 + up * 5.0) + 0.4 * sin(TIME * 13.1 + phase));
	VERTEX.y *= 1.0 + 0.16 * sin(TIME * 7.9 + phase * 1.3) * up + 0.07 * sin(TIME * 17.0 + phase) * up;
}

void fragment() {
	ALBEDO = texture(albedo_texture, UV).rgb;
}
