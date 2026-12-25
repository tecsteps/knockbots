@group(1) @binding(0) var<uniform> mat: Material;
@group(1) @binding(1) var tBase: texture_2d<f32>;
@group(1) @binding(2) var tNormal: texture_2d<f32>;
@group(1) @binding(3) var tOrm: texture_2d<f32>;
@group(1) @binding(4) var tEmissive: texture_2d<f32>;
@group(1) @binding(5) var sMat: sampler;
@group(1) @binding(6) var tWear: texture_2d<f32>;       // r wear order, g cavity, b paint mask
