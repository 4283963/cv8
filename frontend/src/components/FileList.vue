<template>
  <div class="file-list-container">
    <div class="file-list-header">
      <div class="header-left">
        <el-input
          v-model="searchText"
          placeholder="搜索文件路径..."
          :prefix-icon="Search"
          clearable
          style="width: 280px;"
        />
        <el-select v-model="filterGrade" placeholder="按等级筛选" clearable style="width: 140px; margin-left: 10px;">
          <el-option label="A (优秀)" value="A" />
          <el-option label="B (良好)" value="B" />
          <el-option label="C (一般)" value="C" />
          <el-option label="D (较差)" value="D" />
          <el-option label="F (危险)" value="F" />
        </el-select>
      </div>
      <div class="header-right">
        <span class="file-count">共 {{ filteredFiles.length }} 个文件</span>
        <el-button :icon="Sort" @click="toggleSort">
          {{ sortByScore ? '按分数排序' : '按路径排序' }}
        </el-button>
      </div>
    </div>

    <div class="file-table-wrapper">
      <el-table
        :data="sortedFiles"
        v-loading="loading"
        stripe
        style="width: 100%"
        @row-click="handleRowClick"
        highlight-current-row
      >
        <el-table-column label="等级" width="70" align="center">
          <template #default="{ row }">
            <el-tag
              :type="getGradeTagType(row.grade)"
              effect="dark"
              size="small"
              style="font-weight: 600;"
            >
              {{ row.grade }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="分数" width="80" align="center">
          <template #default="{ row }">
            <span class="score-value" :style="{ color: row.grade_color }">
              {{ row.score }}
            </span>
          </template>
        </el-table-column>

        <el-table-column prop="filename" label="文件名" width="180">
          <template #default="{ row }">
            <div class="filename-cell">
              <el-icon :size="14" color="#909399"><Document /></el-icon>
              <span :title="row.filename">{{ row.filename }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="relative_path" label="文件路径" min-width="200">
          <template #default="{ row }">
            <span class="path-text" :title="row.relative_path">{{ row.relative_path }}</span>
          </template>
        </el-table-column>

        <el-table-column label="语言" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.language === 'go' ? 'info' : 'success'">
              {{ row.language.toUpperCase() }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="total_lines" label="行数" width="80" align="center" />

        <el-table-column label="技术债" width="200" align="center">
          <template #default="{ row }">
            <div class="debt-badges">
              <el-tooltip content="TODO / FIXME" placement="top">
                <el-tag v-if="row.todo_count" size="small" type="warning" effect="plain">
                  TODO {{ row.todo_count }}
                </el-tag>
              </el-tooltip>
              <el-tooltip content="硬编码" placement="top">
                <el-tag v-if="row.hardcode_count" size="small" type="danger" effect="plain">
                  硬编码 {{ row.hardcode_count }}
                </el-tag>
              </el-tooltip>
              <el-tooltip content="长函数" placement="top">
                <el-tag v-if="row.long_function_count" size="small" type="warning" effect="plain">
                  长函数 {{ row.long_function_count }}
                </el-tag>
              </el-tooltip>
            </div>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="100" align="center">
          <template #default="{ row }">
            <el-button type="primary" link :icon="View" @click.stop="handleRowClick(row)">
              查看
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div v-if="!loading && filteredFiles.length === 0" class="empty-state">
      <el-empty description="没有匹配的文件" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { Search, Sort, Document, View } from '@element-plus/icons-vue'

const props = defineProps({
  files: {
    type: Array,
    default: () => []
  },
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['select-file'])

const searchText = ref('')
const filterGrade = ref('')
const sortByScore = ref(true)

const filteredFiles = computed(() => {
  let result = [...props.files]

  if (searchText.value) {
    const keyword = searchText.value.toLowerCase()
    result = result.filter(f =>
      f.filename.toLowerCase().includes(keyword) ||
      f.relative_path.toLowerCase().includes(keyword)
    )
  }

  if (filterGrade.value) {
    result = result.filter(f => f.grade === filterGrade.value)
  }

  return result
})

const sortedFiles = computed(() => {
  const files = [...filteredFiles.value]
  if (sortByScore.value) {
    return files.sort((a, b) => a.score - b.score)
  } else {
    return files.sort((a, b) => a.relative_path.localeCompare(b.relative_path))
  }
})

const toggleSort = () => {
  sortByScore.value = !sortByScore.value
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

const handleRowClick = (row) => {
  emit('select-file', row)
}
</script>

<style scoped>
.file-list-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
  min-height: 0;
}

.file-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.file-count {
  font-size: 13px;
  color: #909399;
}

.file-table-wrapper {
  flex: 1;
  min-height: 0;
  overflow: auto;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
}

.filename-cell {
  display: flex;
  align-items: center;
  gap: 6px;
  overflow: hidden;
}

.filename-cell span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.path-text {
  font-size: 12px;
  color: #909399;
  font-family: monospace;
}

.score-value {
  font-weight: 700;
  font-size: 15px;
}

.debt-badges {
  display: flex;
  gap: 4px;
  justify-content: center;
  flex-wrap: wrap;
}

.empty-state {
  padding: 40px 0;
}

:deep(.el-table__row) {
  cursor: pointer;
}
</style>
