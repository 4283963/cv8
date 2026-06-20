<template>
  <div ref="editorContainer" class="monaco-editor-wrapper"></div>
</template>

<script setup>
import { ref, onMounted, watch, onBeforeUnmount, shallowRef } from 'vue'
import * as monaco from 'monaco-editor'

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  },
  language: {
    type: String,
    default: 'python'
  },
  readOnly: {
    type: Boolean,
    default: false
  },
  theme: {
    type: String,
    default: 'vs-dark'
  },
  options: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:modelValue'])

const editorContainer = ref(null)
const editor = shallowRef(null)

const getLanguageId = (lang) => {
  const map = {
    go: 'go',
    python: 'python'
  }
  return map[lang] || 'plaintext'
}

onMounted(() => {
  editor.value = monaco.editor.create(editorContainer.value, {
    value: props.modelValue,
    language: getLanguageId(props.language),
    readOnly: props.readOnly,
    theme: props.theme,
    minimap: { enabled: true },
    fontSize: 14,
    lineNumbers: 'on',
    scrollBeyondLastLine: false,
    automaticLayout: true,
    tabSize: 4,
    wordWrap: 'on',
    ...props.options
  })

  editor.value.onDidChangeModelContent(() => {
    emit('update:modelValue', editor.value.getValue())
  })
})

watch(() => props.modelValue, (newVal) => {
  if (editor.value && newVal !== editor.value.getValue()) {
    editor.value.setValue(newVal)
  }
})

watch(() => props.language, (newLang) => {
  if (editor.value) {
    const model = editor.value.getModel()
    if (model) {
      monaco.editor.setModelLanguage(model, getLanguageId(newLang))
    }
  }
})

onBeforeUnmount(() => {
  if (editor.value) {
    editor.value.dispose()
  }
})

defineExpose({
  getEditor: () => editor.value
})
</script>

<style scoped>
.monaco-editor-wrapper {
  width: 100%;
  height: 100%;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  overflow: hidden;
}
</style>
