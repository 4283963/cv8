<template>
  <div class="app-container">
    <header class="app-header">
      <div class="header-content">
        <div class="title-section">
          <el-icon :size="28" color="#409eff"><Document /></el-icon>
          <h1>代码智能注释助手</h1>
        </div>
        <div class="controls">
          <el-select
            v-model="language"
            placeholder="选择语言"
            style="width: 140px; margin-right: 12px;"
          >
            <el-option label="Python" value="python" />
            <el-option label="Go" value="go" />
          </el-select>
          <el-button
            type="primary"
            :icon="MagicStick"
            :loading="analyzing"
            @click="handleAnalyze"
            size="large"
          >
            {{ analyzing ? '分析中...' : '一键分析' }}
          </el-button>
          <el-button
            :icon="Refresh"
            @click="handleReset"
            size="large"
            style="margin-left: 8px;"
          >
            重置
          </el-button>
        </div>
      </div>
    </header>

    <main class="app-main">
      <div class="editors-section">
        <div class="editor-panel">
          <div class="panel-header">
            <el-icon :size="16" color="#909399"><Edit /></el-icon>
            <span class="panel-title">原始代码</span>
          </div>
          <div class="editor-wrapper">
            <MonacoEditor
              v-model="originalCode"
              :language="language"
              :read-only="analyzing"
            />
          </div>
        </div>

        <div class="editor-panel">
          <div class="panel-header">
            <el-icon :size="16" color="#67c23a"><CircleCheck /></el-icon>
            <span class="panel-title">添加注释后</span>
            <el-button
              v-if="commentedCode"
              type="success"
              link
              :icon="CopyDocument"
              @click="copyCommentedCode"
              style="margin-left: auto;"
            >
              复制代码
            </el-button>
          </div>
          <div class="editor-wrapper">
            <MonacoEditor
              v-model="commentedCode"
              :language="language"
              :read-only="true"
            />
          </div>
        </div>
      </div>

      <div v-if="issues.length > 0" class="issues-section">
        <div class="panel-header">
          <el-icon :size="16" color="#e6a23c"><Warning /></el-icon>
          <span class="panel-title">代码问题审查 ({{ issues.length }} 项)</span>
        </div>
        <div class="issues-list">
          <el-collapse v-model="activeIssues">
            <el-collapse-item
              v-for="(issue, index) in issues"
              :key="index"
              :name="index"
            >
              <template #title>
                <div class="issue-title">
                  <el-tag
                    :type="getSeverityType(issue.severity)"
                    size="small"
                    effect="dark"
                    style="margin-right: 10px;"
                  >
                    {{ getSeverityText(issue.severity) }}
                  </el-tag>
                  <span class="issue-line" v-if="issue.line">第 {{ issue.line }} 行</span>
                  <span class="issue-desc">{{ issue.description }}</span>
                </div>
              </template>
              <div class="issue-content">
                <p><strong>问题描述：</strong>{{ issue.description }}</p>
                <p v-if="issue.suggestion"><strong>改进建议：</strong>{{ issue.suggestion }}</p>
              </div>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Document,
  MagicStick,
  Refresh,
  Edit,
  CircleCheck,
  CopyDocument,
  Warning
} from '@element-plus/icons-vue'
import MonacoEditor from './components/MonacoEditor.vue'
import { analyzeCode as apiAnalyzeCode } from './api/index.js'

const SAMPLE_PYTHON = `def fibonacci(n):
    if n <= 0:
        return []
    result = []
    a, b = 0, 1
    for i in range(n):
        result.append(a)
        a, b = b, a + b
    return result


def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    pivot = arr[0]
    left = []
    right = []
    for i in range(1, len(arr)):
        if arr[i] < pivot:
            left.append(arr[i])
        else:
            right.append(arr[i])
    return quick_sort(left) + [pivot] + quick_sort(right)


numbers = [3, 6, 8, 10, 1, 2, 1]
print(fibonacci(10))
print(quick_sort(numbers))
`

const SAMPLE_GO = `package main

import "fmt"

func Fibonacci(n int) []int {
	if n <= 0 {
		return []int{}
	}
	result := make([]int, n)
	a, b := 0, 1
	for i := 0; i < n; i++ {
		result[i] = a
		a, b = b, a+b
	}
	return result
}

func QuickSort(arr []int) []int {
	if len(arr) <= 1 {
		return arr
	}
	pivot := arr[0]
	var left, right []int
	for i := 1; i < len(arr); i++ {
		if arr[i] < pivot {
			left = append(left, arr[i])
		} else {
			right = append(right, arr[i])
		}
	}
	return append(append(QuickSort(left), pivot), QuickSort(right)...)
}

func main() {
	numbers := []int{3, 6, 8, 10, 1, 2, 1}
	fmt.Println(Fibonacci(10))
	fmt.Println(QuickSort(numbers))
}
`

const language = ref('python')
const originalCode = ref(SAMPLE_PYTHON)
const commentedCode = ref('')
const issues = ref([])
const analyzing = ref(false)
const activeIssues = ref([])

language.value === 'python' ? SAMPLE_PYTHON : SAMPLE_GO

const handleAnalyze = async () => {
  if (!originalCode.value.trim()) {
    ElMessage.warning('请输入要分析的代码')
    return
  }

  analyzing.value = true
  commentedCode.value = ''
  issues.value = []
  activeIssues.value = []

  try {
    const res = await apiAnalyzeCode(originalCode.value, language.value)
    if (res.data.success) {
      commentedCode.value = res.data.commented_code
      issues.value = res.data.issues || []
      if (issues.value.length > 0) {
        activeIssues.value = issues.value.map((_, i) => i)
      }
      ElMessage.success('分析完成')
    } else {
      ElMessage.error(res.data.error || '分析失败')
    }
  } catch (error) {
    ElMessage.error('请求失败: ' + (error.response?.data?.error || error.message))
  } finally {
    analyzing.value = false
  }
}

const handleReset = () => {
  originalCode.value = language.value === 'python' ? SAMPLE_PYTHON : SAMPLE_GO
  commentedCode.value = ''
  issues.value = []
  activeIssues.value = []
  ElMessage.info('已重置')
}

const copyCommentedCode = async () => {
  try {
    await navigator.clipboard.writeText(commentedCode.value)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败')
  }
}

const getSeverityType = (severity) => {
  const map = { high: 'danger', medium: 'warning', low: 'info' }
  return map[severity] || 'info'
}

const getSeverityText = (severity) => {
  const map = { high: '严重', medium: '中等', low: '轻微' }
  return map[severity] || '未知'
}
</script>

<style scoped>
.app-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
}

.app-header {
  background: #ffffff;
  border-bottom: 1px solid #e4e7ed;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.04);
  flex-shrink: 0;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 28px;
}

.title-section {
  display: flex;
  align-items: center;
  gap: 10px;
}

.title-section h1 {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.controls {
  display: flex;
  align-items: center;
}

.app-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 16px 28px 24px;
  gap: 16px;
  overflow: hidden;
}

.editors-section {
  display: flex;
  gap: 16px;
  flex: 1;
  min-height: 0;
}

.editor-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #ffffff;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
  overflow: hidden;
  min-width: 0;
}

.panel-header {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 10px 16px;
  background: #fafafa;
  border-bottom: 1px solid #ebeef5;
  flex-shrink: 0;
}

.panel-title {
  font-size: 14px;
  font-weight: 600;
  color: #606266;
}

.editor-wrapper {
  flex: 1;
  min-height: 0;
}

.issues-section {
  background: #ffffff;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
  overflow: hidden;
  flex-shrink: 0;
  max-height: 280px;
  display: flex;
  flex-direction: column;
}

.issues-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 16px;
}

.issue-title {
  display: flex;
  align-items: center;
  flex: 1;
}

.issue-line {
  color: #909399;
  font-size: 13px;
  margin-right: 10px;
}

.issue-desc {
  color: #303133;
  font-size: 14px;
}

.issue-content {
  padding: 8px 0;
  line-height: 1.8;
  color: #606266;
  font-size: 13px;
}

.issue-content p {
  margin: 4px 0;
}
</style>
