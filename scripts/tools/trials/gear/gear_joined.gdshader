shader_type spatial;
render_mode cull_disabled;

// Every worn piece in one surface, each with its own albedo: UV2.x says which. Otherwise as the imported materials are:
// albedo only, rough, no specular.
uniform sampler2D albedo_0 : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D albedo_1 : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D albedo_2 : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D albedo_3 : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D albedo_4 : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D albedo_5 : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D albedo_6 : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D albedo_7 : source_color, filter_linear_mipmap, repeat_enable;

void fragment() {
	int piece = int(UV2.x + 0.5);
	vec2 across = dFdx(UV); // taken here, because inside a branch they aren't defined
	vec2 down = dFdy(UV);
	vec3 c;
	if (piece == 0) {
		c = textureGrad(albedo_0, UV, across, down).rgb;
	} else if (piece == 1) {
		c = textureGrad(albedo_1, UV, across, down).rgb;
	} else if (piece == 2) {
		c = textureGrad(albedo_2, UV, across, down).rgb;
	} else if (piece == 3) {
		c = textureGrad(albedo_3, UV, across, down).rgb;
	} else if (piece == 4) {
		c = textureGrad(albedo_4, UV, across, down).rgb;
	} else if (piece == 5) {
		c = textureGrad(albedo_5, UV, across, down).rgb;
	} else if (piece == 6) {
		c = textureGrad(albedo_6, UV, across, down).rgb;
	} else {
		c = textureGrad(albedo_7, UV, across, down).rgb;
	}
	ALBEDO = c;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
