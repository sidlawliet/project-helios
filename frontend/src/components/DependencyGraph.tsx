"use client";

import { useEffect, useState, useCallback } from "react";
import ReactFlow, {
  useNodesState,
  useEdgesState,
  Controls,
  Background,
  MiniMap,
  MarkerType,
} from "reactflow";
import "reactflow/dist/style.css";

interface GraphData {
  nodes: any[];
  edges: any[];
}

export default function DependencyGraph({ analysisId }: { analysisId: string }) {
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [loading, setLoading] = useState(true);
  const [selectedFile, setSelectedFile] = useState<any>(null);

  useEffect(() => {
    fetch(`/api/v1/analyses/${analysisId}/dependency-graph`)
      .then((r) => r.json())
      .then((data: GraphData) => {
        // Auto-layout: dagre would be ideal, but simple radial is fine for MVP
        const dirNodes = data.nodes.filter((n) => n.data.type === "directory");
        const fileNodes = data.nodes.filter((n) => n.data.type === "file");

        // Simple layout: directories on left column, files fan out
        const layoutedNodes = data.nodes.map((node, i) => {
          const isDir = node.data.type === "directory";
          const dirIdx = dirNodes.findIndex((d) => d.id === node.id);
          const fileIdx = fileNodes.findIndex((d) => d.id === node.id);
          return {
            ...node,
            position: isDir
              ? { x: 50, y: dirIdx * 60 + 20 }
              : { x: 350 + (fileIdx % 2) * 200, y: Math.floor(fileIdx / 2) * 50 + 20 },
          };
        });

        setNodes(layoutedNodes);
        setEdges(data.edges);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [analysisId]);

  const onNodeClick = useCallback((_: any, node: any) => {
    if (node.data.type === "file") {
      setSelectedFile(node.data);
    } else {
      setSelectedFile(null);
    }
  }, []);

  if (loading) {
    return (
      <div className="card h-[400px] flex items-center justify-center">
        <div className="text-gray-500">Loading dependency graph...</div>
      </div>
    );
  }

  if (nodes.length === 0) {
    return (
      <div className="card h-[400px] flex items-center justify-center">
        <div className="text-center text-gray-500">
          <div className="text-3xl mb-2">🔗</div>
          <p>No dependency data available</p>
        </div>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
      <div className="lg:col-span-3 card p-0 overflow-hidden" style={{ height: "500px" }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onNodeClick={onNodeClick}
          fitView
          attributionPosition="bottom-left"
        >
          <Controls />
          <Background color="#1f2937" gap={20} />
          <MiniMap
            nodeStrokeColor="#6366f1"
            nodeColor="#1e1b4b"
            maskColor="rgba(0,0,0,0.7)"
            style={{ background: "#0f172a" }}
          />
        </ReactFlow>
      </div>
      <div className="card">
        <h3 className="font-semibold mb-3 text-sm">Node Details</h3>
        {selectedFile ? (
          <div className="space-y-3 text-sm">
            <div>
              <span className="text-gray-500 text-xs">File</span>
              <p className="font-mono text-xs mt-0.5 break-all">{selectedFile.path}</p>
            </div>
            <div>
              <span className="text-gray-500 text-xs">Language</span>
              <p className="capitalize">{selectedFile.language || "unknown"}</p>
            </div>
            <div>
              <span className="text-gray-500 text-xs">Lines of Code</span>
              <p>{selectedFile.loc || "?"}</p>
            </div>
          </div>
        ) : (
          <div className="text-sm text-gray-500">
            <p>Click a file node to see details.</p>
            <p className="mt-2 text-xs text-gray-600">
              Directory nodes are shown in blue, files by language color.
            </p>
          </div>
        )}
        <div className="mt-4 pt-3 border-t border-gray-800">
          <div className="text-xs text-gray-500">
            <span className="font-semibold">{nodes.length}</span> nodes,{" "}
            <span className="font-semibold">{edges.length}</span> edges
          </div>
        </div>
      </div>
    </div>
  );
}