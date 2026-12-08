import { useEffect, useState } from "react";
import { BrowserRouter, NavLink, Route, Routes } from "react-router-dom";
import { apiFetch, urlRelatorioCsv } from "./api";

const formatarMoeda = (valor) =>
  Number(valor || 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

const formatarData = (iso) => {
  if (!iso) return "-";
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
};

function Catalogo({ carrinho, adicionar, setSlow }) {
  const [produtos, setProdutos] = useState([]);
  const [categorias, setCategorias] = useState([]);
  const [q, setQ] = useState("");
  const [categoria, setCategoria] = useState("");
  const [page, setPage] = useState(1);
  const [paginas, setPaginas] = useState(1);
  const [loading, setLoading] = useState(true);
  const [erro, setErro] = useState("");

  useEffect(() => {
    apiFetch("/api/categorias").then((d) => setCategorias(d.categorias || [])).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setErro("");
    const params = new URLSearchParams({ page, per_page: 12 });
    if (q) params.set("q", q);
    if (categoria) params.set("categoria", categoria);
    apiFetch(`/api/produtos?${params}`, {}, setSlow)
      .then((d) => {
        setProdutos(d.produtos || []);
        setPaginas(d.paginas || 1);
      })
      .catch((e) => setErro(e.message))
      .finally(() => setLoading(false));
  }, [q, categoria, page, setSlow]);

  return (
    <div>
      <div className="filtros">
        <input
          placeholder="Buscar por SKU, peça ou aplicação (ex: Gol, Filtro)..."
          value={q}
          onChange={(e) => { setPage(1); setQ(e.target.value); }}
        />
        <select value={categoria} onChange={(e) => { setPage(1); setCategoria(e.target.value); }}>
          <option value="">Todas as categorias</option>
          {categorias.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
      </div>

      {erro && <div className="banner-erro">{erro}</div>}
      {loading ? <p>Carregando catálogo...</p> : produtos.length === 0 ? <p>Nenhuma peça encontrada.</p> : (
        <div className="grid">
          {produtos.map((p) => {
            const noCarrinho = carrinho.find((i) => i.produto.id === p.id)?.quantidade || 0;
            const critico = p.estoque <= p.estoque_minimo;
            return (
              <div className="card" key={p.id}>
                <div>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                    <span className="sku">{p.sku}</span>
                    <span className={`badge ${critico ? "badge-critico" : ""}`}>
                      Estoque: {p.estoque}
                    </span>
                  </div>
                  <h3 style={{ fontSize: "1rem", marginBottom: 4 }}>{p.nome}</h3>
                  <p style={{ fontSize: "0.82rem", color: "#64748b" }}>{p.aplicacao}</p>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span className="preco">{formatarMoeda(p.preco)}</span>
                  <button
                    disabled={p.estoque === 0 || noCarrinho >= p.estoque}
                    onClick={() => adicionar(p)}
                  >
                    {p.estoque === 0 ? "Sem estoque" : noCarrinho > 0 ? `+1 (${noCarrinho})` : "Adicionar"}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {paginas > 1 && (
        <div className="paginacao">
          <button className="sec" disabled={page <= 1} onClick={() => setPage(page - 1)}>Anterior</button>
          <span>Página {page} de {paginas}</span>
          <button className="sec" disabled={page >= paginas} onClick={() => setPage(page + 1)}>Próxima</button>
        </div>
      )}
    </div>
  );
}

function Carrinho({ clienteId, carrinho, alterarQtd, limpar, setSlow }) {
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState("");
  const [sucesso, setSucesso] = useState("");

  const total = carrinho.reduce((acc, i) => acc + Number(i.produto.preco) * i.quantidade, 0);

  async function finalizar() {
    if (!clienteId) return setErro("Selecione um cliente no topo da página.");
    setEnviando(true);
    setErro("");
    setSucesso("");
    try {
      const res = await apiFetch("/api/pedidos", {
        method: "POST",
        body: JSON.stringify({
          cliente_id: Number(clienteId),
          itens: carrinho.map((i) => ({ produto_id: i.produto.id, quantidade: i.quantidade })),
        }),
      }, setSlow);
      limpar();
      setSucesso(`Pedido #${res.id} criado com sucesso! Total: ${formatarMoeda(res.total)}`);
    } catch (e) {
      setErro(e.message);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Carrinho de Pedido B2B</h2>
      {erro && <div className="banner-erro">{erro}</div>}
      {sucesso && <div className="banner-ok">{sucesso}</div>}
      {carrinho.length === 0 ? <p>Seu carrinho está vazio. Adicione peças no Catálogo.</p> : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>SKU</th><th>Peça</th><th>Unitário</th><th>Qtd</th><th>Subtotal</th></tr>
              </thead>
              <tbody>
                {carrinho.map(({ produto, quantidade }) => (
                  <tr key={produto.id}>
                    <td>{produto.sku}</td>
                    <td>{produto.nome}</td>
                    <td>{formatarMoeda(produto.preco)}</td>
                    <td>
                      <button className="sec" onClick={() => alterarQtd(produto.id, quantidade - 1)}>-</button>
                      <span style={{ margin: "0 0.6rem" }}>{quantidade}</span>
                      <button className="sec" disabled={quantidade >= produto.estoque} onClick={() => alterarQtd(produto.id, quantidade + 1)}>+</button>
                    </td>
                    <td>{formatarMoeda(Number(produto.preco) * quantidade)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ marginTop: "1rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
            <strong style={{ fontSize: "1.2rem" }}>Total: {formatarMoeda(total)}</strong>
            <button disabled={enviando} onClick={finalizar}>
              {enviando ? "Processando..." : "Finalizar Pedido"}
            </button>
          </div>
        </>
      )}
    </div>
  );
}

function Pedidos({ clienteId, setSlow }) {
  const [pedidos, setPedidos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [erro, setErro] = useState("");

  function carregar() {
    setLoading(true);
    const query = clienteId ? `?cliente_id=${clienteId}` : "";
    apiFetch(`/api/pedidos${query}`, {}, setSlow)
      .then((d) => setPedidos(d.pedidos || []))
      .catch((e) => setErro(e.message))
      .finally(() => setLoading(false));
  }

  useEffect(() => { carregar(); }, [clienteId]);

  async function mudarStatus(id, novoStatus) {
    const msg =
      novoStatus === "CANCELADO"
        ? `Confirmar CANCELAMENTO do pedido #${id}? O estoque das peças será devolvido.`
        : `Confirmar alteração do pedido #${id} para "${novoStatus}"?`;
    if (!window.confirm(msg)) return;

    try {
      setErro("");
      await apiFetch(`/api/pedidos/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status: novoStatus }),
      });
      carregar();
    } catch (e) {
      setErro(e.message);
    }
  }

  const proximoStatus = { PENDENTE: "SEPARANDO", SEPARANDO: "ENVIADO", ENVIADO: "ENTREGUE" };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "1rem" }}>
        <h2>Pedidos Realizados</h2>
        <a href={urlRelatorioCsv()} target="_blank" rel="noreferrer">
          <button className="sec">Exportar Vendas (.CSV)</button>
        </a>
      </div>
      {erro && <div className="banner-erro">{erro}</div>}
      {loading ? <p>Carregando pedidos...</p> : pedidos.length === 0 ? <p>Nenhum pedido encontrado.</p> : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>#</th><th>Cliente</th><th>Data</th><th>Itens</th><th>Total</th><th>Status</th><th>Ações</th></tr>
            </thead>
            <tbody>
              {pedidos.map((p) => (
                <tr key={p.id}>
                  <td><strong>#{p.id}</strong></td>
                  <td>{p.cliente}</td>
                  <td>{formatarData(p.criado_em)}</td>
                  <td>
                    <div>{p.itens.length} item(ns)</div>
                    <div className="itens-resumo">
                      {p.itens.map((i) => `${i.quantidade}x ${i.sku}`).join(", ")}
                    </div>
                  </td>
                  <td><strong>{formatarMoeda(p.total)}</strong></td>
                  <td><span className="badge">{p.status}</span></td>
                  <td>
                    <div style={{ display: "flex", gap: "0.4rem" }}>
                      {proximoStatus[p.status] && (
                        <button className="sec" onClick={() => mudarStatus(p.id, proximoStatus[p.status])}>
                          Avançar ({proximoStatus[p.status]})
                        </button>
                      )}
                      {(p.status === "PENDENTE" || p.status === "SEPARANDO") && (
                        <button className="danger" onClick={() => mudarStatus(p.id, "CANCELADO")}>
                          Cancelar
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function EstoqueCritico({ setSlow }) {
  const [itens, setItens] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiFetch("/api/produtos/estoque-critico", {}, setSlow)
      .then((d) => setItens(d.produtos || []))
      .finally(() => setLoading(false));
  }, [setSlow]);

  return (
    <div>
      <h2 style={{ marginBottom: "1rem" }}>Painel de Estoque Crítico (Reposição)</h2>
      {loading ? <p>Verificando estoque...</p> : itens.length === 0 ? <p>Nenhum produto abaixo do estoque mínimo.</p> : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>SKU</th><th>Produto</th><th>Categoria</th><th>Estoque Atual</th><th>Mínimo</th></tr>
            </thead>
            <tbody>
              {itens.map((p) => (
                <tr key={p.id}>
                  <td><strong>{p.sku}</strong></td>
                  <td>{p.nome}</td>
                  <td>{p.categoria}</td>
                  <td><span className="badge badge-critico">{p.estoque} un</span></td>
                  <td>{p.estoque_minimo} un</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function App() {
  const [clientes, setClientes] = useState([]);
  const [clienteId, setClienteId] = useState("");
  const [carrinho, setCarrinho] = useState([]);
  const [slow, setSlow] = useState(false);

  useEffect(() => {
    apiFetch("/api/clientes", {}, setSlow)
      .then((d) => {
        const lista = d.clientes || [];
        setClientes(lista);
        if (lista.length > 0) setClienteId(String(lista[0].id));
      })
      .catch(() => {});
  }, []);

  function adicionar(produto) {
    setCarrinho((prev) => {
      const existe = prev.find((i) => i.produto.id === produto.id);
      if (existe) {
        return prev.map((i) => i.produto.id === produto.id ? { ...i, quantidade: i.quantidade + 1 } : i);
      }
      return [...prev, { produto, quantidade: 1 }];
    });
  }

  function alterarQtd(produtoId, qtd) {
    if (qtd <= 0) {
      setCarrinho((prev) => prev.filter((i) => i.produto.id !== produtoId));
    } else {
      setCarrinho((prev) => prev.map((i) => i.produto.id === produtoId ? { ...i, quantidade: qtd } : i));
    }
  }

  const totalItens = carrinho.reduce((acc, i) => acc + i.quantidade, 0);

  return (
    <BrowserRouter>
      <header className="topbar">
        <div className="brand">Pedido<span>Peças</span> B2B</div>
        <nav className="nav">
          <NavLink to="/" end>Catálogo</NavLink>
          <NavLink to="/carrinho">Carrinho ({totalItens})</NavLink>
          <NavLink to="/pedidos">Meus Pedidos</NavLink>
          <NavLink to="/estoque-critico">Estoque Crítico</NavLink>
        </nav>
        <div className="cliente-box">
          <label>Cliente:</label>
          <select value={clienteId} onChange={(e) => setClienteId(e.target.value)}>
            {clientes.map((c) => (
              <option key={c.id} value={c.id}>{c.nome} ({c.cidade})</option>
            ))}
          </select>
        </div>
      </header>

      <main className="container">
        {slow && (
          <div className="banner-slow">
            Acordando o servidor (plano gratuito)... Aguarde alguns segundos.
          </div>
        )}
        <Routes>
          <Route path="/" element={<Catalogo carrinho={carrinho} adicionar={adicionar} setSlow={setSlow} />} />
          <Route path="/carrinho" element={<Carrinho clienteId={clienteId} carrinho={carrinho} alterarQtd={alterarQtd} limpar={() => setCarrinho([])} setSlow={setSlow} />} />
          <Route path="/pedidos" element={<Pedidos clienteId={clienteId} setSlow={setSlow} />} />
          <Route path="/estoque-critico" element={<EstoqueCritico setSlow={setSlow} />} />
        </Routes>
      </main>
    </BrowserRouter>
  );
}
