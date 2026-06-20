<template>
  <div class="file-detail">
    <div class="detail-header">
      <div class="header-left">
        <el-button :icon="ArrowLeft" text @click="$emit('back')">
          返回文件列表
        </el-button>
        <div class="file-info">
          <el-icon :size="18" color="#409eff"><Document /></el-icon>
          <span class="file-path" :title="fileDetail.relative_path">{{ fileDetail.relative_path }}</span>
          <el-tag size="small" :type="fileDetail.language === 'go' ? 'info' : 'success'" style="margin-left: 8px;">
            {{ fileDetail.language?.toUpperCase() }}
          </el-tag>
        </div>
      </div>
      <div class="header-right">
        <div class="file-score" :style="{ color: fileDetail.score?.grade_color }">
          <span class="score-label">得分:</span>
          <span class="score-num">{{ fileDetail.score?.score }}</span>
          <el-tag
            :type="getGradeTagType(fileDetail.score?.grade)"
            effect="dark"
            size="small"
            style="margin-left: 6px;"
          >
            {{ fileDetail.score?.grade }}
          </el-tag>
        </div>
      </div>
    </div>

    <div class="detail-stats">
      <div class="stat-item">
        <span class="stat-label">代码行数</span>
        <span class="stat-value">{{ fileDetail.total_lines }}</span>
      </div>
      <div class="stat-item">
        <span class="stat-label">TODO</span>
        <el-tag size="small" type="warning">{{ fileDetail.todos?.length || 0 }}</el-tag>
      </div>
      <div class="stat-item">
        <span class="stat-label">硬编码</span>
        <el-tag size="small" type="danger">{{ fileDetail.hardcodes?.length || 0 }}</el-tag>
      </div>
      <div class="stat-item">
        <span class="stat-label">长函数</span>
        <el-tag size="small" type="warning">{{ fileDetail.long_functions?.length || 0 }}</el-tag>
      </div>
      <div class="stat-item">
        <span class="stat-label">大模型建议</span>
        <el-tag size="small" type="info">{{ fileDetail.llm_issues?.length || 0 }}</el-tag>
      </div>
    </div>

    <div class="detail-content">
      <div class="editors-section">
        <div class="editor-panel">
          <div class="panel-header">
            <el-icon :size="16" color="#909399"><Edit /></el-icon>
            <span class="panel-title">原始代码</span>
          </div>
          <div class="editor-wrapper">
            <MonacoEditor
              v-model="originalCode"
              :language="fileDetail.language || 'python'"
              :read-only="true"
            />
          </div>
        </div>

        <div class="editor-panel">
          <div class="panel-header">
            <el-icon :size="16" color="#67c23a"><CircleCheck /></el-icon>
            <span class="panel-title">添加注释后</span>
            <el-button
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
              :language="fileDetail.language || 'python'"
              :read-only="true"
            />
          </div>
        </div>
      </div>

      <div v-if="allIssues.length > 0" class="issues-section">
        <div class="panel-header">
          <el-icon :size="16" color="#e6a23c"><Warning /></el-icon>
          <span class="panel-title">问题列表 ({{ allIssues.length }} 项)</span>
          <div style="margin-left: auto; display: flex; gap: 8px;">
            <el-tag size="small" type="success" effect="plain">静态检测</el-tag>
            <el-tag size="small" type="info" effect="plain">AI 分析</el-tag>
          </div>
        </div>
        <div class="issues-list">
          <el-collapse v-model="activeIssues">
            <el-collapse-item
              v-for="(issue, index) in allIssues"
              :key="index"
              :name="index"
            >
              <template #title>
                <div class="issue-title">
                  <el-tag
                    v-if="issue.source === 'static'"
                    size="small"
                    type="success"
                    effect="dark"
                    style="margin-right: 6px;"
                  >
                    静态
                  </el-tag>
                  <el-tag
                    v-else
                    size="small"
                    type="info"
                    effect="dark"
                    style="margin-right: 6px;"
                  >
                    AI
                  </el-tag>
                  <el-tag
                    :type="getSeverityType(issue.severity)"
                    size="small"
                    effect="dark"
                    style="margin-right: 10px;"
                  >
                    {{ getSeverityText(issue.severity) }}
                  </el-tag>
                  <span class="issue-line" v-if="issue.line">第 {{ issue.line }} 行</span>
                  <span class="issue-type" v-if="issue.type">
                    · {{ getTypeLabel(issue.type) }}
                  </span>
                  <span class="issue-desc">{{ issue.description || issue.content }}</span>
                </div>
              </template>
              <div class="issue-content">
                <p v-if="issue.type">
                  <strong>类型：</strong>{{ getTypeLabel(issue.type) }}
                </p>
                <p>
                  <strong>问题描述：</strong>{{ issue.description || issue.content }}
                </p>
                <p v-if="issue.suggestion">
                  <strong>改进建议：</strong>{{ issue.suggestion }}
                </p>
                <p v-if="issue.matched">
                  <strong>匹配内容：</strong><code>{{ issue.matched }}</code>
                </p>
                <p v-if="issue.keyword">
                  <strong>敏感关键字：</strong><code>{{ issue.keyword }}</code>
                </p>
                <p v-if="issue.function_name">
                  <strong>函数名：</strong><code>{{ issue.function_name }}</code>
                  <span style="margin-left: 10px;">({{ issue.lines }} 行)</span>
                </p>
              </div>
            </el-collapse-item>
          </el-collapse>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import {
  ArrowLeft,
  Document,
  Edit,
  CircleCheck,
  CopyDocument,
  Warning
} from '@element-plus/icons-vue'
import MonacoEditor from './MonacoEditor.vue'

const props = defineProps({
  fileDetail: {
    type: Object,
    default: () => ({})
  }
})

defineEmits(['back'])

const originalCode = ref('')
const commentedCode = ref('')
const activeIssues = ref([])

watch(() => props.fileDetail, (newVal) => {
  if (newVal) {
    originalCode.value = newVal.original_code || ''
    commentedCode.value = newVal.commented_code || ''
    activeIssues.value = allIssues.value.map((_, i) => i)
  }
}, { immediate: true, deep: true })

const allIssues = computed(() => {
  return props.fileDetail.all_issues || []
})

const getSeverityType = (severity) => {
  const map = { high: 'danger', medium: 'warning', low: 'info' }
  return map[severity] || 'info'
}

const getSeverityText = (severity) => {
  const map = { high: '严重', medium: '中等', low: '轻微' }
  return map[severity] || '未知'
}

const getTypeLabel = (type) => {
  const map = {
    'TODO': '待办事项',
    'hardcode': '硬编码',
    'long_function': '长函数',
    'llm_high': 'AI 发现-严重',
    'llm_medium': 'AI 发现-中等',
    'llm_low': 'AI 发现-轻微'
  }
  return map[type] || type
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

const copyCommentedCode = async () => {
  try {
    await navigator.clipboard.writeText(commentedCode.value)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.error('复制失败')
  }
}
</script>

<style scoped>
.file-detail {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  margin-bottom: 12px;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.file-info {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  overflow: hidden;
}

.file-path {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: monospace;
}

.file-score {
  display: flex;
  align-items: center;
}

.score-label {
  font-size: 13px;
  color: #606266;
  margin-right: 6px;
}

.score-num {
  font-size: 20px;
  font-weight: 700;
  margin-right: 4px;
}

.detail-stats {
  display: flex;
  gap: 24px;
  padding: 10px 16px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  margin-bottom: 12px;
  flex-shrink: 0;
  flex-wrap: wrap;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}

.stat-label {
  color: #909399;
}

.stat-value {
  font-weight: 600;
  color: #303133;
}

.detail-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
}

.editors-section {
  display: flex;
  gap: 12px;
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
  max-height: 320px;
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
  flex-wrap: wrap;
  gap: 4px;
}

.issue-line {
  color: #909399;
  font-size: 13px;
}

.issue-type {
  color: #909399;
  font-size: 13px;
  margin-right: 8px;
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

.issue-content code {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
  font-size: 12px;
  color: #f56c6c;
}
</style>
