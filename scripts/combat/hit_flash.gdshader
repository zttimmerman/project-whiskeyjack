shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled, shadows_disabled;

// The flat pale layer HitFlash.gd lays over whoever is hit. A file, not a StandardMaterial3D made for each hit: that one's
// shader is compiled anew every time, a 0.1 s freeze
uniform vec3 color : source_color = vec3(1.0);
uniform float strength = 0.0;

void fragment() {
	ALBEDO = color;
	ALPHA = strength;
}
