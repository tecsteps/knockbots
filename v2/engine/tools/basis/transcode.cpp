// KTX2 -> GPU block data. Runs in a plain worker (web/basis-worker.js).
#include <emscripten/emscripten.h>
#include "transcoder/basisu_transcoder.h"
#include <cstdlib>
using namespace basist;
#define API extern "C" EMSCRIPTEN_KEEPALIVE
static ktx2_transcoder* t;
static uint32_t info[9];
API uint32_t* open_ktx2(const void* d, uint32_t n) {
  static bool once = (basisu_transcoder_init(), true); (void)once;
  delete t; t = new ktx2_transcoder;
  if (!t->init(d, n) || !t->start_transcoding()) return nullptr;
  info[0] = t->get_width(); info[1] = t->get_height(); info[2] = t->get_levels(); info[3] = std::max(1u, t->get_layers()) * t->get_faces();
  info[4] = t->get_faces(); info[5] = t->is_hdr(); info[6] = t->get_has_alpha(); info[7] = t->is_srgb(); info[8] = uint32_t(t->get_basis_tex_format());
  return info;
}
static uint32_t blocks(const ktx2_image_level_info& i, transcoder_texture_format f) {
  uint32_t w = basis_get_block_width(f), h = basis_get_block_height(f);
  return ((i.m_orig_width + w - 1) / w) * ((i.m_orig_height + h - 1) / h);
}
// Writes every layer and face of one level contiguously.
API uint32_t level_bytes(uint32_t level, int fmt) {
  ktx2_image_level_info i; if (!t->get_image_level_info(i, level, 0, 0)) return 0;
  auto f = transcoder_texture_format(fmt);
  uint32_t one = basis_transcoder_format_is_uncompressed(f) ? i.m_orig_width * i.m_orig_height * basis_get_uncompressed_bytes_per_pixel(f)
    : blocks(i, f) * basis_get_bytes_per_block_or_pixel(f);
  return one * info[3];
}
API int transcode_level(uint32_t level, int fmt, uint8_t* out) {
  ktx2_image_level_info i; if (!t->get_image_level_info(i, level, 0, 0)) return 0;
  auto f = transcoder_texture_format(fmt); bool raw = basis_transcoder_format_is_uncompressed(f);
  uint32_t units = raw ? i.m_orig_width * i.m_orig_height : blocks(i, f), one = level_bytes(level, fmt) / info[3];
  uint32_t faces = info[4];
  for (uint32_t k = 0; k < info[3]; k++) if (!t->transcode_image_level(level, k / faces, k % faces, out + k * one, units, f, 0, raw ? i.m_orig_width : 0, raw ? i.m_orig_height : 0)) return 0;
  return 1;
}
