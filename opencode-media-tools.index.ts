// Vendored reference copy of the global opencode `media-tools` plugin
// (live install: ~/.config/opencode/plugins/media-tools/index.ts).
// NOTE: generate submits via gen_z.py (Z-Image-Turbo int8, 8-step finals
// recipe, frozen proven graph). The old inline 4-step SDXL-Turbo workflow is
// retired: it produced draft-quality output regardless of checkpoint, and
// sd_xl_turbo_1.0_fp16 was removed from the machine on 2026-10-20.
import { Plugin } from '@opencode/plugin'
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'

const run = promisify(execFile)
const VENV_PY = process.env.ART_VENV_PY
const PIPELINE_DIR = process.env.ART_PIPELINE_DIR
if (!VENV_PY) throw new Error('ART_VENV_PY is not set (venv python; see art-pipeline docs/MACHINE-SETUP.md)')
if (!PIPELINE_DIR) throw new Error('ART_PIPELINE_DIR is not set (art-pipeline repo checkout; see docs/MACHINE-SETUP.md)')
const GEN_Z = PIPELINE_DIR + '/gen_z.py'

export default Plugin.define({
  id: 'media-tools',
  async setup(ctx) {
    await ctx.tool.transform((editor) => {
      editor.namespace({ name: 'media', description: 'Local brand asset pipeline (ComfyUI + Pillow + rembg)' })
      editor.add({
        name: 'generate',
        description: 'Generate a PNG locally with ComfyUI via Z-Image-Turbo int8 (8-step finals recipe, frozen proven graph, workflow embedded). Requires the ComfyUI server running (ART_COMFY_URL).',
        input: {
          type: 'object',
          properties: {
            prompt: { type: 'string' },
            out: { type: 'string', description: 'Absolute output path, e.g. asset file in the app repo' },
            negative: { type: 'string', description: 'Optional negative prompt; sensible character block is applied by default' },
            w: { type: 'number', description: 'Default 1024. Keep native buckets; off-bucket sizes are unproven on this machine' },
            h: { type: 'number', description: 'Default 1024' },
            seed: { type: 'number', description: 'Required for reproducibility; omit for random' },
          },
          required: ['prompt', 'out'],
          additionalProperties: false,
        },
        options: { namespace: 'media', codemode: true },
        execute: async (input, context) => {
          const { prompt, out, negative, w, h, seed } = input as {
            prompt: string; out: string; negative?: string; w?: number; h?: number; seed?: number
          }
          await context.progress({ status: 'generating' })
          const args: string[] = [GEN_Z, '--prompt', prompt, '--out', out, '--prefix', 'opencode']
          if (negative) args.push('--negative', negative)
          if (w) args.push('--w', String(Math.round(w)))
          if (h) args.push('--h', String(Math.round(h)))
          if (seed !== undefined) args.push('--seed', String(Math.round(seed)))
          await run(VENV_PY, args, { signal: context.signal as any })
          return { content: `generated ${out}` }
        },
      })
      editor.add({
        name: 'upscale',
        description: 'Upscale a PNG with Pillow (CPU).',
        input: {
          type: 'object',
          properties: {
            inn: { type: 'string' },
            out: { type: 'string' },
            scale: { type: 'number' },
          },
          required: ['inn', 'out'],
          additionalProperties: false,
        },
        options: { namespace: 'media', codemode: true },
        execute: async (input, context) => {
          const { inn, out, scale } = input as { inn: string; out: string; scale?: number }
          await context.progress({ status: 'upscaling' })
          await run(VENV_PY, [join(PIPELINE_DIR, 'upscale.py'), '--inn', inn, '--out', out, '--scale', String(scale ?? 2)], { signal: context.signal as any })
          return { content: `upscaled ${out}` }
        },
      })
      editor.add({
        name: 'rmbg',
        description: 'Remove image background with rembg (isnet-general-use).',
        input: {
          type: 'object',
          properties: { inn: { type: 'string' }, out: { type: 'string' } },
          required: ['inn', 'out'],
          additionalProperties: false,
        },
        options: { namespace: 'media', codemode: true },
        execute: async (input, context) => {
          const { inn, out } = input as { inn: string; out: string }
          await context.progress({ status: 'removing background' })
          await run(VENV_PY, [join(PIPELINE_DIR, 'rmbg.py'), '--inn', inn, '--out', out], { signal: context.signal as any })
          return { content: `background removed ${out}` }
        },
      })
    })
  },
})
