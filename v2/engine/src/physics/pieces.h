// What tears off, when, and with which shape. Shared by the module and its test.
#pragma once
#include "anim/rig.h"
#include "fight/state.h"
#include "physics/bodies.h"
#include <string>
namespace kb::phys {
enum Part { ArmL, ArmR, LegL, LegR, HeadPart, PauldronL, PauldronR, ShinL, ShinR, Parts };
extern const char* const kModule[Parts];                 // module names of the art contract
extern const char* const kBone[Parts];                   // the bone a part hangs on
uint32_t lost(const FightState& g, int side);            // bit per part, the contract's thresholds
// Sphere cloud of a part in a solved pose. lo, hi: the module's bounds in the bind pose, lo > hi if unknown. robot: place in kFighterNames, -1 for a body without measured hulls.
std::vector<Ball> shape(const std::vector<anim::Bone>& bones, const std::vector<mat4>& bind, const std::vector<mat4>& world, int part, vec3 lo, vec3 hi, int robot = -1);
struct Mark { std::string bone; vec3 p; };                // a point of the outline in the bind pose
std::vector<Mark> outline(int robot, int part, vec3 lo, vec3 hi);   // measured on the finished model (hulls.h), empty if there is none; the last one is the middle of the metal
std::vector<Mark> farPoints(int robot);                  // of the trunk: chimneys, feathers, ring; p from the joint in the bind pose
struct Launch { vec3 v, spin; };
// Away from the attacker, up, and to the back of the lane. Same state, same flight.
Launch launch(const FightState& g, int side, int part, vec3 from, vec3 bodySpeed);
}  // namespace kb::phys
