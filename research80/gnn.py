"""D75 follow-up. Small AST message passing baseline on the grouped pilot only."""
import ast
import hashlib
import json
import numpy as np
import torch
from torch import nn
from research75.models import SEED,STUDY,data,score

def graph(source):
    root=ast.parse(source)
    labels=[]
    edges=[]
    def visit(node,parent):
        i=len(labels)
        token=type(node).__name__
        if isinstance(node,ast.Attribute):token+="."+node.attr
        if isinstance(node,ast.alias):token+="."+node.name
        labels.append(int(hashlib.sha256(token.encode()).hexdigest()[:8],16)%1024)
        if parent is not None:edges.extend([(parent,i),(i,parent)])
        for child in ast.iter_child_nodes(node):visit(child,i)
    visit(root,None)
    adj=torch.eye(len(labels))
    for a,b in edges:adj[a,b]=1
    return torch.tensor(labels),adj/adj.sum(1,keepdim=True)

class ASTNet(nn.Module):
    def __init__(self,classes):
        super().__init__()
        self.embed=nn.Embedding(1024,24)
        self.layers=nn.ModuleList([nn.Linear(48,24) for _ in range(2)])
        self.head=nn.Linear(24,classes)
    def forward(self,tokens,adj,mask):
        h=self.embed(tokens)
        for layer in self.layers:
            h=layer(torch.cat([h,adj.bmm(h)],dim=-1)).relu()
        return self.head(h.masked_fill(~mask.unsqueeze(-1),-torch.inf).amax(1))

def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    cases,sources,y,splits=data()
    graphs=list(map(graph,sources))
    n=max(len(t) for t,a in graphs)
    tokens=torch.zeros((len(graphs),n),dtype=torch.long)
    mask=torch.zeros_like(tokens,dtype=torch.bool)
    adj=torch.zeros(len(graphs),n,n)
    for i,(t,a) in enumerate(graphs):
        tokens[i,:len(t)]=t
        mask[i,:len(t)]=True
        adj[i,:len(t),:len(t)]=a
    labels,index=np.unique(y,return_inverse=True)
    outputs=np.empty_like(y)
    records=[]
    for fold,(train,test) in enumerate(splits):
        torch.manual_seed(SEED+fold)
        model=ASTNet(len(labels))
        opt=torch.optim.Adam(model.parameters(),lr=.01)
        def predict(ids):
            return model(tokens[ids],adj[ids],mask[ids])
        for _ in range(40):
            opt.zero_grad()
            loss=nn.functional.cross_entropy(predict(train),torch.tensor(index[train],dtype=torch.long))
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():outputs[test]=labels[predict(test).argmax(1).numpy()]
        for i in test:records.append(dict(id=cases[i]["id"],prediction=str(outputs[i]),fold=fold))
    result=dict(scope="Developer-authored synthetic pilot. Four parse failures excluded. Advisory research only.",
                seed=SEED,torch=torch.__version__,scores=score(y,outputs),predictions=records)
    (STUDY/"D100R_GNN.json").write_text(json.dumps(result,indent=2))
    print(result["scores"])

if __name__=="__main__":main()
