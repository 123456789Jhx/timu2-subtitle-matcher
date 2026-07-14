<template>
  <div>
    <el-button @click="$router.push(`/task/${route.params.id}`)" style="margin-bottom: 16px">← 返回片段</el-button>
    <div style="display: flex; justify-content: space-between; align-items: center">
      <h2>素材匹配结果</h2>
      <el-button type="primary" @click="doMatch" :loading="matching">重新匹配</el-button>
    </div>

    <div v-if="!segments.length" style="text-align: center; color: #999; padding: 40px">
      点击「重新匹配」开始匹配素材
    </div>

    <!-- 每段字幕+匹配结果 -->
    <el-card v-for="seg in segments" :key="seg.segment.id" style="margin-bottom: 24px">
      <template #header>
        <div style="display: flex; align-items: center; gap: 8px">
          <el-tag type="info">#{{ seg.segment.index + 1 }}</el-tag>
          <span style="font-weight: bold">{{ seg.segment.text.substring(0, 80) }}...</span>
          <el-tag v-for="kw in seg.segment.keywords" :key="kw" size="small" type="warning">{{ kw }}</el-tag>
        </div>
      </template>

      <el-row :gutter="12">
        <el-col :span="8" v-for="m in seg.matches" :key="m.id">
          <el-card :class="{ 'selected-card': m.is_selected }" shadow="hover"
            @click="selectMatchItem(m)" style="cursor: pointer">
            <img v-if="m.material" :src="m.material.file_path"
              style="width: 100%; height: 180px; object-fit: cover; border-radius: 4px" />
            <div v-else style="width: 100%; height: 180px; background: #f5f5f5; border-radius: 4px; display: flex; align-items: center; justify-content: center; color: #ccc">素材已删除</div>
            <div style="margin-top: 8px">
              <div style="font-weight: bold">{{ m.material?.title || '-' }}</div>
              <div style="color: #67C23A; font-size: 13px">匹配度: {{ m.score?.toFixed(0) || 0 }}分</div>
              <div style="color: #909399; font-size: 12px; margin-top: 4px">{{ m.reason }}</div>
              <el-tag v-if="m.is_selected" type="success" size="small" style="margin-top: 4px">已选中</el-tag>
              <div style="margin-top: 4px">
                <el-tag v-for="tag in m.material?.tags || []" :key="tag" size="small" style="margin-right: 4px">{{ tag }}</el-tag>
              </div>
            </div>
          </el-card>
        </el-col>
        <el-col :span="8" v-if="!seg.matches?.length">
          <div style="color: #999; padding: 20px">暂无匹配素材，请点击"重新匹配"</div>
        </el-col>
      </el-row>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getMatches, runMatching, selectMatch } from '../api'

const route = useRoute()
const id = route.params.id
const segments = ref([])
const matching = ref(false)

const load = async () => {
  try { segments.value = await getMatches(id) } catch (e) { console.error(e) }
}
const doMatch = async () => {
  matching.value = true
  try {
    await runMatching(id)
    ElMessage.success('匹配完成')
    load()
  } catch (e) { ElMessage.error('匹配失败') }
  finally { matching.value = false }
}
const selectMatchItem = async (m) => {
  try {
    await selectMatch(m.id)
    load()
  } catch (e) { ElMessage.error('操作失败') }
}

onMounted(load)
</script>

<style scoped>
.selected-card {
  border: 2px solid #67C23A !important;
  background: #f0f9eb;
}
</style>
