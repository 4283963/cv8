<template>
  <div class="app-container">
    <header class="app-header">
      <div class="header-content">
        <div class="title-section">
          <el-icon :size="28" color="#409eff"><Document /></el-icon>
          <h1>代码智能注释助手</h1>
          <el-tag type="info" effect="plain" style="margin-left: 10px;">v2.0</el-tag>
        </div>
        <div class="mode-switch">
          <el-radio-group v-model="currentMode" @change="handleModeChange">
            <el-radio-button value="single">
              <el-icon :size="14"><Edit /></el-icon>
              <span>单文件模式</span>
            </el-radio-button>
            <el-radio-button value="project">
              <el-icon :size="14"><FolderOpened /></el-icon>
              <span>项目扫描模式</span>
            </el-radio-button>
          </el-radio-group>
        </div>
      </div>
    </header>

    <main class="app-main">
      <!-- 单文件模式 -->
      <template v-if="currentMode === 'single'">
        <div class="single-file-controls">
          <el-select
            v-model="language"
            placeholder="选择语言"
            style="width: 140px;"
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
            @click="handleResetSingle"
            size="large"
          >
            重置
          </el-button>
        </div>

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
      </template>

      <!-- 项目扫描模式 -->
      <template v-else-if="currentMode === 'project'">
        <!-- 路径输入区域 -->
        <div v-if="scanView === 'input'" class="path-input-section">
          <div class="path-input-card">
            <div class="path-input-header">
              <el-icon :size="22" color="#409eff"><FolderOpened /></el-icon>
              <span class="input-title">输入项目路径</span>
            </div>
            <div class="path-input-body">
              <el-input
                v-model="projectPath"
                placeholder="请输入项目的绝对路径，例如: /Users/username/projects/my-python-project"
                size="large"
                :prefix-icon="Folder"
                clearable
                @keyup.enter="startProjectScan"
              >
                <template #append>
                  <el-button
                    type="primary"
                    :icon="Search"
                    :loading="scanning"
                    @click="startProjectScan"
                  >
                    开始扫描
                  </el-button>
                </template>
              </el-input>

              <div class="path-options">
                <el-checkbox v-model="enableLlm">
                  启用 AI 大模型添加注释（需要配置大模型服务）
                </el-checkbox>
                <el-tooltip content="多个目录用逗号分隔，例如: tests,docs,vendor" placement="right">
                  <el-input
                    v-model="ignoreDirsInput"
                    placeholder="忽略目录 (可选)"
                    style="width: 240px;"
                    size="small"
                  />
                </el-tooltip>
              </div>

              <div class="path-tips">
                <el-alert
                  title="说明"
                  type="info"
                  :closable="false"
                  show-icon
                >
                  <template #default>
                    <ul>
                      <li>支持递归扫描目录下所有 <strong>.py</strong> 和 <strong>.go</strong> 源文件</li>
                      <li>自动跳过 <code>.git</code>、<code>node_modules</code>、<code>venv</code> 等常见目录</li>
                      <li>每个文件将进行静态检测（TODO、硬编码、长函数），可选 AI 注释和代码审查</li>
                      <li>扫描结果将显示项目整体的技术债评分</li>
                    </ul>
                  </template>
                </el-alert>
              </div>
            </div>
          </div>
        </div>

        <!-- 扫描进度 -->
        <div v-else-if="scanView === 'progress'" class="scan-progress-section">
          <ScanProgress
            :status="scanStatus"
            :processed-files="processedFiles"
            :total-files="totalFiles"
            :error="scanError"
            :project-score="projectScore"
          />
          <div class="progress-actions">
            <el-button @click="resetProjectScan">取消 / 返回</el-button>
            <el-button
              v-if="scanStatus === 'completed'"
              type="primary"
              @click="showDashboard"
            >
              查看完整报告
            </el-button>
          </div>
        </div>

        <!-- 仪表盘 + 文件列表 -->
        <div v-else-if="scanView === 'dashboard'" class="dashboard-section">
          <div class="dashboard-nav">
            <el-button :icon="ArrowLeft" text @click="resetProjectScan">
              重新扫描
            </el-button>
            <el-tabs v-model="dashboardTab" style="margin-left: auto;">
              <el-tab-pane label="项目概览" name="overview" />
              <el-tab-pane label="文件列表" name="files" />
            </el-tabs>
          </div>

          <div v-show="dashboardTab === 'overview'" class="overview-panel">
            <Dashboard :project-score="projectScore" />

            <div v-if="projectScore.worst_files?.length > 0" class="worst-files-section">
              <div class="section-header">
                <el-icon :size="16" color="#f56c6c"><TrendCharts /></el-icon>
                <span class="section-title">需要优先处理的文件</span>
              </div>
              <el-table
                :data="projectScore.worst_files.slice(0, 10)"
                size="small"
                stripe
                @row-click="handleFileClick"
                style="cursor: pointer;"
              >
                <el-table-column label="排名" width="60" align="center">
                  <template #default="{ $index }">
                    <el-tag :type="$index < 3 ? 'danger' : 'warning'" effect="dark" size="small">
                      #{{ $index + 1 }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="等级" width="70" align="center">
                  <template #default="{ row }">
                    <el-tag
                      :type="getGradeTagType(row.grade)"
                      effect="dark"
                      size="small"
                    >
                      {{ row.grade }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="分数" width="70" align="center">
                  <template #default="{ row }">
                    <span :style="{ color: row.grade_color, fontWeight: 'bold' }">
                      {{ row.score }}
                    </span>
                  </template>
                </el-table-column>
                <el-table-column prop="relative_path" label="文件路径" min-width="300">
                  <template #default="{ row }">
                    <span class="path-text" :title="row.relative_path">
                      {{ row.relative_path }}
                    </span>
                  </template>
                </el-table-column>
                <el-table-column prop="total_lines" label="行数" width="80" align="center" />
                <el-table-column label="问题数" width="100" align="center">
                  <template #default="{ row }">
                    <el-tag size="small" type="warning">
                      {{ row.static_issues + row.llm_issues }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </div>

          <div v-show="dashboardTab === 'files'" class="files-panel">
            <FileList
              :files="allFiles"
              :loading="loadingFiles"
              @select-file="handleFileClick"
            />
          </div>
        </div>

        <!-- 文件详情 -->
        <div v-else-if="scanView === 'file-detail'" class="file-detail-section">
          <FileDetail
            :file-detail="currentFileDetail"
            @back="backToFileList"
          />
        </div>
      </template>
    </main>
  </div>
</template>

<script setup>
import { ref, watch, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Document,
  MagicStick,
  Refresh,
  Edit,
  CircleCheck,
  CopyDocument,
  Warning,
  FolderOpened,
  Folder,
  Search,
  ArrowLeft,
  TrendCharts
} from '@element-plus/icons-vue'
import MonacoEditor from './components/MonacoEditor.vue'
import Dashboard from './components/Dashboard.vue'
import FileList from './components/FileList.vue'
import FileDetail from './components/FileDetail.vue'
import ScanProgress from './components/ScanProgress.vue'
import {
  analyzeCode as apiAnalyzeCode,
  startScan as apiStartScan,
  getScanStatus as apiGetScanStatus,
  getScanFiles as apiGetScanFiles,
  getFileDetail as apiGetFileDetail
} from './api/index.js'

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

const currentMode = ref('project')
const language = ref('python')
const originalCode = ref(SAMPLE_PYTHON)
const commentedCode = ref('')
const issues = ref([])
const analyzing = ref(false)
const activeIssues = ref([])

const scanView = ref('input')
const dashboardTab = ref('overview')
const projectPath = ref('')
const enableLlm = ref(true)
const ignoreDirsInput = ref('')
const scanning = ref(false)

const currentTaskId = ref('')
const scanStatus = ref('scanning')
const processedFiles = ref(0)
const totalFiles = ref(0)
const scanError = ref('')
const projectScore = ref({})
const allFiles = ref([])
const loadingFiles = ref(false)
const currentFileDetail = ref({})

let pollTimer = null

const handleModeChange = (mode) => {
  if (mode === 'project') {
    stopPolling()
    resetProjectState()
  }
}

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

const handleResetSingle = () => {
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

const startProjectScan = async () => {
  if (!projectPath.value.trim()) {
    ElMessage.warning('请输入项目路径')
    return
  }

  scanning.value = true
  scanError.value = ''

  try {
    const ignoreDirs = ignoreDirsInput.value
      .split(',')
      .map(d => d.trim())
      .filter(d => d)

    const res = await apiStartScan(
      projectPath.value.trim(),
      enableLlm.value,
      ignoreDirs,
      []
    )

    if (res.data.success) {
      currentTaskId.value = res.data.task_id
      scanView.value = 'progress'
      scanStatus.value = 'scanning'
      startPolling()
    } else {
      ElMessage.error(res.data.error || '启动扫描失败')
      scanning.value = false
    }
  } catch (error) {
    ElMessage.error('请求失败: ' + (error.response?.data?.error || error.message))
    scanning.value = false
  }
}

const startPolling = () => {
  stopPolling()
  pollTimer = setInterval(async () => {
    try {
      const res = await apiGetScanStatus(currentTaskId.value)
      if (res.data.success) {
        const data = res.data.data
        scanStatus.value = data.status
        processedFiles.value = data.processed_files
        totalFiles.value = data.total_files
        scanError.value = data.error

        if (data.status === 'completed') {
          projectScore.value = data.project_score || {}
          stopPolling()
        } else if (data.status === 'failed') {
          stopPolling()
          scanning.value = false
        }
      }
    } catch (error) {
      console.error('Polling error:', error)
    }
  }, 1500)
}

const stopPolling = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const resetProjectState = () => {
  stopPolling()
  scanView.value = 'input'
  scanStatus.value = 'scanning'
  processedFiles.value = 0
  totalFiles.value = 0
  scanError.value = ''
  projectScore.value = {}
  allFiles.value = []
  currentFileDetail.value = {}
  scanning.value = false
  currentTaskId.value = ''
  loadingFiles.value = false
}

const resetProjectScan = () => {
  resetProjectState()
}

const showDashboard = async () => {
  scanView.value = 'dashboard'
  dashboardTab.value = 'overview'
  loadFileList()
}

const loadFileList = async () => {
  loadingFiles.value = true
  try {
    const res = await apiGetScanFiles(currentTaskId.value)
    if (res.data.success) {
      allFiles.value = res.data.files || []
    }
  } catch (error) {
    ElMessage.error('加载文件列表失败: ' + (error.response?.data?.error || error.message))
  } finally {
    loadingFiles.value = false
  }
}

const handleFileClick = async (row) => {
  try {
    const res = await apiGetFileDetail(currentTaskId.value, row.relative_path)
    if (res.data.success) {
      currentFileDetail.value = res.data.data
      scanView.value = 'file-detail'
    }
  } catch (error) {
    ElMessage.error('加载文件详情失败: ' + (error.response?.data?.error || error.message))
  }
}

const backToFileList = () => {
  scanView.value = 'dashboard'
  dashboardTab.value = 'files'
}

const getSeverityType = (severity) => {
  const map = { high: 'danger', medium: 'warning', low: 'info' }
  return map[severity] || 'info'
}

const getSeverityText = (severity) => {
  const map = { high: '严重', medium: '中等', low: '轻微' }
  return map[severity] || '未知'
}

const getGradeTagType = (grade) => {
  const map = {
    'A': 'success',
    'B': 'success',
    'C': 'warning',
    'D': 'danger',
    'F': 'danger'
  }
  return map[grade] || 'info'
}

watch(language, (newLang) => {
  if (!commentedCode.value && !analyzing.value) {
    originalCode.value = newLang === 'python' ? SAMPLE_PYTHON : SAMPLE_GO
  }
})

onUnmounted(() => {
  stopPolling()
})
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
  padding: 12px 28px;
}

.title-section {
  display: flex;
  align-items: center;
  gap: 10px;
}

.title-section h1 {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.mode-switch :deep(.el-radio-button__inner) {
  display: flex;
  align-items: center;
  gap: 6px;
}

.app-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 14px 28px 20px;
  gap: 14px;
  overflow: hidden;
}

.single-file-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.editors-section {
  display: flex;
  gap: 14px;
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
  max-height: 260px;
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

.path-input-section {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding-top: 60px;
  min-height: 0;
}

.path-input-card {
  width: 100%;
  max-width: 720px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.path-input-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 20px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.input-title {
  font-size: 18px;
  font-weight: 600;
}

.path-input-body {
  padding: 24px;
}

.path-options {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-top: 16px;
  flex-wrap: wrap;
}

.path-tips {
  margin-top: 20px;
}

.path-tips :deep(.el-alert__description) ul {
  padding-left: 20px;
  margin: 0;
}

.path-tips :deep(.el-alert__description) li {
  margin: 4px 0;
  font-size: 13px;
  line-height: 1.6;
}

.path-tips code {
  background: #ecf5ff;
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 12px;
  color: #409eff;
}

.scan-progress-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.progress-actions {
  display: flex;
  justify-content: center;
  gap: 12px;
  padding: 20px;
  flex-shrink: 0;
}

.dashboard-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-height: 0;
  overflow: hidden;
}

.dashboard-nav {
  display: flex;
  align-items: center;
  background: #fff;
  padding: 0 16px;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  flex-shrink: 0;
}

.dashboard-nav :deep(.el-tabs__header) {
  margin-bottom: 0;
}

.overview-panel {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.worst-files-section {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 16px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.path-text {
  font-size: 13px;
  color: #606266;
  font-family: monospace;
}

.files-panel {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.file-detail-section {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

@media (max-width: 768px) {
  .header-content {
    flex-direction: column;
    gap: 10px;
    align-items: flex-start;
  }

  .editors-section {
    flex-direction: column;
  }

  .path-input-section {
    padding-top: 20px;
  }
}
</style>
