shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled, depth_test_disabled;

// A four-pointed glint that faces the camera and grows with `strength` (ChargeGlint.gd). His own arm doesn't hide it
uniform vec3 color : source_color = vec3(1.0, 0.91, 0.77);
uniform float strength = 0.0;

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = abs(UV * 2.0 - 1.0) / max(strength, 0.001);
	float star = pow(p.x, 0.36) + pow(p.y, 0.36);
	ALBEDO = color;
	ALPHA = strength * (1.0 - smoothstep(0.7, 1.0, star));
}
