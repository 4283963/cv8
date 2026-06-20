<template>
  <div class="scan-progress">
    <el-result
      :icon="statusIcon"
      :title="statusText"
      :sub-title="subTitle"
    >
      <template #extra>
        <div v-if="status === 'scanning' || status === 'analyzing'" class="progress-info">
          <el-progress
            :percentage="progressPercent"
            :status="status === 'failed' ? 'exception' : undefined'"
            style="width: 300px;"
          />
          <div class="progress-text">
            已处理 {{ processedFiles }} / {{ totalFiles }} 个文件
          </div>
        </div>
        <div v-else-if="status === 'completed'" class="completed-info">
          <el-descriptions :column="3" size="small" border>
            <el-descriptions-item label="扫描文件数">
              {{ totalFiles }}
            </el-descriptions-item>
            <el-descriptions-item label="总代码行">
              {{ projectScore.total_lines?.toLocaleString() || 0 }}
            </el-descriptions-item>
            <el-descriptions-item label="技术债得分">
              <span :style="{ color: projectScore.grade_color, fontWeight: 'bold' }">
                {{ projectScore.score }} / 100 ({{ projectScore.grade }})
              </span>
            </el-descriptions-item>
          </el-descriptions>
        </div>
        <div v-else-if="status === 'failed'" class="error-info">
          <el-alert
            :title="error"
            type="error"
            show-icon
            :closable="false"
          />
        </div>
      </template>
    </el-result>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: {
    type: String,
    default: 'scanning'
  },
  processedFiles: {
    type: Number,
    default: 0
  },
  totalFiles: {
    type: Number,
    default: 0
  },
  error: {
    type: String,
    default: ''
  },
  projectScore: {
    type: Object,
    default: () => ({})
  }
})

const progressPercent = computed(() => {
  if (props.totalFiles === 0) return 0
  return Math.round((props.processedFiles / props.totalFiles) * 100)
})

const statusIcon = computed(() => {
  const map = {
    scanning: 'loading',
    analyzing: 'loading',
    completed: 'success',
    failed: 'error'
  }
  return map[props.status] || 'info'
})

const statusText = computed(() => {
  const map = {
    scanning: '正在扫描项目文件...',
    analyzing: '正在分析代码...',
    completed: '分析完成',
    failed: '分析失败'
  }
  return map[props.status] || '处理中'
})

const subTitle = computed(() => {
  if (props.status === 'scanning') {
    return '正在遍历目录，查找所有源代码文件'
  } else if (props.status === 'analyzing') {
    return '正在调用 AI 模型为每个文件添加注释并检测问题'
  } else if (props.status === 'completed') {
    return '所有文件分析完成，点击下方按钮查看详细报告'
  } else if (props.status === 'failed') {
    return '扫描或分析过程中出现错误'
  }
  return ''
})
</script>

<style scoped>
.scan-progress {
  display: flex;
  justify-content: center;
  align-items: center;
  flex: 1;
  min-height: 400px;
}

.progress-info {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.progress-text {
  font-size: 13px;
  color: #606266;
}

.completed-info {
  max-width: 600px;
}

.error-info {
  max-width: 500px;
}
</style>
