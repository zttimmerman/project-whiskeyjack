class_name NPC
extends CharacterBody3D

signal quest_reward_given

@export var dialogue_id: String = ""
@export var npc_name: String = ""
## If this quest is complete, use completion_dialogue_id instead of dialogue_id
@export var completion_quest_id: String = ""
@export var completion_dialogue_id: String = ""
## If completion_quest_id is at this stage, talking to this NPC completes the quest
@export var return_stage_id: String = ""

var _player_in_range: bool = false
var _reward_given: bool = false


func _ready() -> void:
	add_to_group("npc")
	QuestManager.quest_completed.connect(_on_quest_completed)


func interact_prompt() -> String:
	return "Talk to %s" % npc_name if not npc_name.is_empty() else "Talk"


func can_interact() -> bool:
	return _can_hand_in() or not _dialogue_now().is_empty()


func interact() -> void:
	if _can_hand_in():
		QuestManager.complete_quest(completion_quest_id)
	var active_dialogue := _dialogue_now()
	if not active_dialogue.is_empty():
		DialogueRunner.start(active_dialogue)


func _can_hand_in() -> bool:
	return (
		not return_stage_id.is_empty()
		and not completion_quest_id.is_empty()
		and QuestManager.get_quest_stage(completion_quest_id) == return_stage_id
	)


func _dialogue_now() -> String:
	var finished := not completion_quest_id.is_empty() and QuestManager.is_quest_complete(completion_quest_id)
	return completion_dialogue_id if finished and not completion_dialogue_id.is_empty() else dialogue_id


# The reward lands when the quest completes, whether interact() or a dialogue mutation completed
# it. A loaded save restores completed quests without the signal, so it isn't given twice.
func _on_quest_completed(quest_id: String) -> void:
	if quest_id != completion_quest_id or completion_quest_id.is_empty() or _reward_given:
		return
	_reward_given = true
	quest_reward_given.emit()


func _on_interact_area_body_entered(body: Node3D) -> void:
	if body.is_in_group("player"):
		_player_in_range = true


func _on_interact_area_body_exited(body: Node3D) -> void:
	if body.is_in_group("player"):
		_player_in_range = false
