extends RefCounted

# What a motion review was made from: the SHA-256 of the model, the library and every clip file the
# library references (a rebuilt clip leaves the library file itself unchanged). motion_review.gd writes
# it into each <clip>_metrics.json, and scripts/judge.py refuses a review that isn't about the files on disk.


# [{"role": "model" | "library" | "clip", "path": <project-relative>, "sha256"}]; a raw pack counts as a library
static func files(model: String, library: String, pack_files: Array) -> Array:
	var out := [_record("model", model)]
	if library != "":
		out.append(_record("library", library))
		for dep in ResourceLoader.get_dependencies(library):
			# "uid::type::path" when the reference has a UID, else the path alone
			out.append(_record("clip", dep.get_slice("::", dep.get_slice_count("::") - 1)))
	for pack: String in pack_files:
		out.append(_record("library", pack))
	return out


# The pack files a --raw argument names ("UAL1:Death01=death_raw,..."), each once
static func packs(raw: String, known: Dictionary) -> Array:
	var out := []
	for spec in raw.split(",", false):
		var path: String = known[spec.get_slice(":", 0)]
		if path not in out:
			out.append(path)
	return out


static func _record(role: String, path: String) -> Dictionary:
	return {"role": role, "path": path.trim_prefix("res://"), "sha256": FileAccess.get_sha256(path)}


# Godot loads the imported copy, and only `--import` or the editor refreshes it. After a rebuild, a review
# without a re-import would photograph the old mesh under the new file's hash.
static func import_is_current(path: String, md5 := "") -> bool:
	var settings := ConfigFile.new()
	if not FileAccess.file_exists(path) or settings.load(path + ".import") != OK:
		return false
	var imported: String = settings.get_value("remap", "path", "")
	var stamp := ConfigFile.new()
	if stamp.load(imported.get_basename() + ".md5") != OK:
		return false
	return stamp.get_value("", "source_md5", "") == (md5 if md5 != "" else FileAccess.get_md5(path))
