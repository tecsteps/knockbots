// On-disk formats shared by the native cooker (tools/cook) and the runtime.
// Little endian, plain structs, versioned. Bump kVersion on any change.
#pragma once
#include <cstdint>

namespace kb::fmt {

constexpr uint32_t kModelMagic = 0x314D424B;  // "KBM1"
constexpr uint32_t kEnvMagic = 0x3145424B;    // "KBE1"
constexpr uint32_t kVersion = 6;
constexpr int kLods = 3;       // 0 camera, 1 shadow and mirror, 2 phone
constexpr int kMaxModules = 64;
constexpr int kMaxJoints = 256;

enum TexSlot { Base, Normal, Orm, Emissive, Wear, TexSlots };  // Wear: r wear order, g cavity, b paint mask
enum TexKind : uint32_t { Color, NormalMap, Data, Hdr };

enum MaterialFlags : uint32_t {
  AlphaMask = 1,     // cutout: glTF alphaMode MASK
  Blend = 2,         // glass and decals: drawn after opaque, sorted
  DoubleSided = 4,
  Planar = 8,        // floor: receives the planar mirror
  Unlit = 16,        // backdrop: emissive only, no lighting
  Coat = 32,
  Aniso = 64,
  Lightmapped = 128,
  NoShadow = 256,    // never cast (backdrop, glass, light cards)
  Shaft = 512,       // additive light shaft with depth fade
  Windows = 1024,    // ambient life: facade whose window cells go on and off
  Drift = 2048,      // ambient life: sky picture that moves with the wind
  Leaf = 8192,       // thin: leaves, cloth, paper let the key light through; how much stands in windows
  Lake = 16384,      // open water, drawn over a mirrored copy of the scenery
  NoMirror = 32768,  // too far away to be seen in the floor
  Sky = 65536,       // sky picture: carries its own haze
  Led = 4096,        // light show: picture wall or tube, drawn by shaders/_led.wgsl; its kind (1, 2) stands in windows
};

struct Texture {
  char file[60];     // relative to the model file; .ktx2
  uint32_t kind;
};

struct Material {
  char name[48];
  float baseColor[4];
  float emissive[3], roughness;
  float metallic, normalScale, occlusion, alphaCutoff;
  float coat, coatRough, aniso, anisoAngle;
  float detailScale, detailStrength, wetness, windows;   // windows: columns * 100 + rows of window cells in one tile
  uint32_t detailLayer, flags;
  int32_t tex[TexSlots];
  uint32_t light;            // LightGroup: which fighter dial scales the emission
};
enum LightGroup : uint32_t { Steady, Power, Heat, Fire };   // Power: optics and status lights, Heat: fracture faces, Fire: a second light with a dial of its own (materials called *_light2, set when the model is read)

struct Module { char name[32]; };

struct Lod { uint32_t first, count; };

struct Prim {
  uint32_t material, module;
  int32_t lightmap;          // atlas layer, -1 none
  uint32_t baseVertex, vertexCount;
  Lod lod[kLods];
  float qmin[3], qscale[3];  // position = qmin + unorm16 * qscale
  float uvMin[2], uvScale[2];
  float bmin[3], bmax[3];
};

struct Joint {
  char name[32];
  int32_t parent;
  float invBind[12];         // 3 rows of the 3x4 matrix, model space to joint
  float t[3], r[4], s[3];    // rest pose, local, glTF space (Y up)
};

// 32 bytes, split into two streams so depth-only passes touch 16.
struct VertexA { uint16_t p[3]; uint16_t tsign; uint8_t j[4]; uint8_t w[4]; };
struct VertexB { int16_t n[2]; int16_t t[2]; uint16_t uv[2]; uint16_t uv1[2]; };
// uv1: lightmap UV on static meshes; on skinned meshes 4 x unorm8 vertex data
// (r curvature .5 = flat, g baked occlusion, b,a free).
static_assert(sizeof(VertexA) == 16 && sizeof(VertexB) == 16);

struct Section { uint32_t offset, bytes, count, raw; };

struct ModelHeader {
  uint32_t magic, version;
  uint32_t skinned;
  uint32_t vertexCount, indexCount;
  float bmin[3], bmax[3];
  Section textures, materials, modules, prims, joints;
  Section vertexA, vertexB, indices;   // meshoptimizer streams
};

// ---------------------------------------------------------------- arena light
struct RectLight {        // half extents along right/up; normal = right x up
  float pos[3], w;
  float right[3], h;
  float up[3], softness;
  float color[3], shadow; // radiance, 1 = casts fighter shadows
};
struct ReflProbe { float pos[3], blend; float bmin[3], _a; float bmax[3], luma; };
struct PointLight { float pos[3], radius; float color[3], _p; };

struct Grade {
  float exposure = 1, contrast = 1, saturation = 1, temperature = 0;
  float tint = 0, lift[3] = {0, 0, 0};
  float gamma[3] = {1, 1, 1}, gain0 = 1;
  float gain[3] = {1, 1, 1}, vignette = .25f;
  float bloom = .04f, bloomRadius = .7f, sharpen = .25f, robotLights = 0;   // robotLights: strength of the lamps the fighters carry, 0 = none
};

struct EnvHeader {
  uint32_t magic, version;
  char model[60]; uint32_t reflProbes;
  RectLight key, rim;
  float probeMin[3]; uint32_t dimX;
  float probeMax[3]; uint32_t dimY;
  uint32_t dimZ, lightmaps, pointLights, keymasks;
  float fogColor[3], fogDensity;
  float fogHeight, fogFalloff, lightmapScale, floorY;
  Grade grade;
  ReflProbe refl[4];
  PointLight points[8];
  Section sh;              // half4, dimX * dimY * (dimZ*3): R, G, B slabs
  char reflFile[60]; uint32_t reflSize;
  char lightmapFile[60]; uint32_t lightmapSize;
  char keymaskFile[60]; uint32_t _p2;   // offset of the ambient life block (life/format.h), 0 = none
};

}  // namespace kb::fmt
