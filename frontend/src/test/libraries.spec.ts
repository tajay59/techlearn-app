// One component library, Vuetify (ADR-0025, TRD DEP-4).
// @vitest-environment node
/// <reference types="node" />
import fs from 'node:fs'
import { expect, it } from 'vitest'

it('no other component library is installed', () => {
  const { dependencies, devDependencies } = JSON.parse(fs.readFileSync('package.json', 'utf8'))
  const names = Object.keys({ ...dependencies, ...devDependencies })
  expect(names).toContain('vuetify')
  expect(
    names.filter(n => /prime(vue|icons|uix)|element-plus|quasar|naive-ui|ant-design/.test(n)),
  ).toEqual([])
})
