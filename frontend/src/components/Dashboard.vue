<template>
  <div class="dashboard">
    <div class="score-section">
      <div class="score-ring" :style="{ borderColor: projectScore.grade_color }">
        <div class="score-value" :style="{ color: projectScore.grade_color }">
          {{ projectScore.score }}
        </div>
        <div class="score-grade" :style="{ color: projectScore.grade_color }">
          {{ projectScore.grade_label }} ({{ projectScore.grade }})
        </div>
      </div>
    </div>

    <div class="stats-cards">
      <div class="stat-card">
        <div class="stat-icon" style="background: #ecf5ff; color: #409eff">
          <el-icon :size="24"><Document /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ projectScore.total_files }}</div>
          <div class="stat-label">文件总数</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: #f0f9eb; color: #67c23a">
          <el-icon :size="24"><Menu /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ projectScore.total_lines.toLocaleString() }}</div>
          <div class="stat-label">代码行数</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon" style="background: #fdf6ec; color: #e6a23c">
          <el-icon :size="24"><Warning /></el-icon>
        </div>
        <div class="stat-content">
          <div class="stat-value">{{ totalIssues }}</div>
          <div class="stat-label">问题总数</div>
        </div>
      </div>
    </div>

    <div class="debt-cards">
      <div class="debt-card">
        <div class="debt-header">
          <el-icon :size="18" color="#e6a23c"><Warning /></el-icon>
          <span class="debt-title">技术债清单</span>
        </div>
        <div class="debt-items">
          <div class="debt-item">
            <span class="debt-item-label">TODO / FIXME</span>
            <el-tag size="small" type="warning">
              {{ projectScore.debt_items?.todos || 0 }} 项
            </el-tag>
          </div>
          <div class="debt-item">
            <span class="debt-item-label">硬编码 / 敏感信息</span>
            <el-tag size="small" type="danger">
              {{ projectScore.debt_items?.hardcodes || 0 }} 项
            </el-tag>
          </div>
          <div class="debt-item">
            <span class="debt-item-label">过长函数</span>
            <el-tag size="small" type="warning">
              {{ projectScore.debt_items?.long_functions || 0 }} 项
            </el-tag>
          </div>
          <div class="debt-item">
            <span class="debt-item-label">大模型发现问题</span>
            <el-tag size="small" type="info">
              {{ projectScore.debt_items?.llm_issues || 0 }} 项
            </el-tag>
          </div>
        </div>
      </div>

      <div class="debt-card">
        <div class="debt-header">
          <el-icon :size="18" color="#f56c6c"><TrendCharts /></el-icon>
          <span class="debt-title">严重程度分布</span>
        </div>
        <div class="severity-bars">
          <div class="severity-bar">
            <div class="severity-label">高危</div>
            <div class="severity-track">
              <div class="severity-fill danger" :style="{ width: highPercent + '%' }"></div>
            </div>
            <div class="severity-count">{{ projectScore.issue_summary?.by_severity?.high || 0 }}</div>
          </div>
          <div class="severity-bar">
            <div class="severity-label">中等</div>
            <div class="severity-track">
              <div class="severity-fill warning" :style="{ width: mediumPercent + '%' }"></div>
            </div>
            <div class="severity-count">{{ projectScore.issue_summary?.by_severity?.medium || 0 }}</div>
          </div>
          <div class="severity-bar">
            <div class="severity-label">轻微</div>
            <div class="severity-track">
              <div class="severity-fill info" :style="{ width: lowPercent + '%' }"></div>
            </div>
            <div class="severity-count">{{ projectScore.issue_summary?.by_severity?.low || 0 }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Document, Menu, Warning, TrendCharts } from '@element-plus/icons-vue'

const props = defineProps({
  projectScore: {
    type: Object,
    default: () => ({})
  }
})

const totalIssues = computed(() => {
  const s = props.projectScore.issue_summary || {}
  return (s.by_severity?.high || 0) + (s.by_severity?.medium || 0) + (s.by_severity?.low || 0)
})

const highPercent = computed(() => {
  const total = totalIssues.value || 1
  const high = props.projectScore.issue_summary?.by_severity?.high || 0
  return Math.round((high / total) * 100
})

const mediumPercent = computed(() => {
  const total = totalIssues.value || 1
  const medium = props.projectScore.issue_summary?.by_severity?.medium || 0
  return Math.round((medium / total) * 100
})

const lowPercent = computed(() => {
  const total = totalIssues.value || 1
  const low = props.projectScore.issue_summary?.by_severity?.low || 0
  return Math.round((low / total) * 100
})
</script>

<style scoped>
.dashboard {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.score-section {
  display: flex;
  justify-content: center;
  padding: 20px 0;
}

.score-ring {
  width: 160px;
  height: 160px;
  border-radius: 50%;
  border: 6px solid;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #fff;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.score-value {
  font-size: 48px;
  font-weight: 700;
  line-height: 1;
}

.score-grade {
  font-size: 14px;
  font-weight: 600;
  margin-top: 6px;
}

.stats-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
}

.stat-icon {
  width: 52px;
  height: 52px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-content {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

.debt-cards {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.debt-card {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 16px;
}

.debt-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
  padding-bottom: 10px;
  border-bottom: 1px solid #f0f0f0;
}

.debt-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.debt-items {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.debt-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 13px;
}

.debt-item-label {
  color: #606266;
}

.severity-bars {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.severity-bar {
  display: flex;
  align-items: center;
  gap: 10px;
}

.severity-label {
  width: 40px;
  font-size: 12px;
  color: #606266;
  flex-shrink: 0;
}

.severity-track {
  flex: 1;
  height: 8px;
  background: #f0f2f5;
  border-radius: 4px;
  overflow: hidden;
}

.severity-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.3s ease;
}

.severity-fill.danger {
  background: #f56c6c;
}

.severity-fill.warning {
  background: #e6a23c;
}

.severity-fill.info {
  background: #909399;
}

.severity-count {
  width: 30px;
  text-align: right;
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  flex-shrink: 0;
}

@media (max-width: 768px) {
  .stats-cards {
    grid-template-columns: 1fr;
  }
  .debt-cards {
    grid-template-columns: 1fr;
  }
}
</style>
