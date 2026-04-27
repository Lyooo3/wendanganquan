<script setup lang="ts">
import type { PropagationNode } from "@weilian/shared";

defineProps<{
  node: PropagationNode;
  activeId: string;
}>();

const emit = defineEmits<{
  select: [node: PropagationNode];
}>();
</script>

<template>
  <div class="tree-node">
    <button :class="['tree-card', { active: node.id === activeId }]" @click="emit('select', node)">
      <strong>{{ node.name }}</strong>
      <small>{{ node.label }} · 分享 {{ node.shares }} 次</small>
    </button>
    <div v-if="node.children?.length" class="tree-children">
      <PropagationTreeNode
        v-for="child in node.children"
        :key="child.id"
        :node="child"
        :active-id="activeId"
        @select="emit('select', $event)"
      />
    </div>
  </div>
</template>

<style scoped>
.tree-node {
  position: relative;
  display: grid;
  gap: 12px;
}

.tree-children {
  margin-left: 22px;
  padding-left: 18px;
  border-left: 1px dashed var(--wl-line-strong);
  display: grid;
  gap: 12px;
}

.tree-card {
  border: 1px solid var(--wl-line);
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.95);
  padding: 14px 16px;
  text-align: left;
  cursor: pointer;
}

.tree-card strong,
.tree-card small {
  display: block;
}

.tree-card small {
  margin-top: 6px;
  color: var(--wl-text-soft);
}

.tree-card.active {
  border-color: var(--wl-primary);
  background: linear-gradient(180deg, #f7fbff, #eef5fc);
  box-shadow: 0 12px 20px rgba(40, 94, 168, 0.1);
}
</style>
