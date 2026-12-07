export type Subsector = { id: string; name: string; tickers: string[] };
export type Sector = { id: string; name: string; aggregate: boolean; groups: Subsector[] };
const group = (id: string, name: string, tickers: string): Subsector => ({ id, name, tickers: tickers.split(' ') });
export const SECTORS: Sector[] = [
  {id:'hardware',name:'AI 硬件',aggregate:true,groups:[
    group('gpu','GPU / ASIC','NVDA AMD AVGO MRVL'),group('cpu','CPU / IP','INTC ARM QCOM'),
    group('dram','HBM / DRAM','MU SKHY'),group('storage','NAND / HDD','SNDK WDC STX'),
    group('optical','光通信 / 硅光','LITE COHR AAOI FN SMTC MTSI AXTI GLW CIEN MRVL NOK'),
    group('network','电互联 / 交换机','ANET CRDO ALAB APH CSCO MRVL'),
    group('servers','AI 服务器 / 企业存储','DELL SMCI HPE CLS JBL NTAP P'),
    group('equipment','半导体设备 / 先进封装','ASML AMAT LRCX KLAC TER AMKR ONTO KEYS FORM'),
    group('foundry','晶圆代工 / EDA','TSM GFS TSEM STM SNPS CDNS'),
  ]},
  {id:'compute',name:'AI 算力与模型',aggregate:true,groups:[
    group('hyperscalers','Hyperscalers','MSFT GOOGL AMZN META ORCL SPCX'),
    group('neocloud','NeoCloud','CRWV NBIS IREN'),group('models','Foundation Models','ANT'),
  ]},
  {id:'software',name:'AI 软件',aggregate:true,groups:[
    group('dataapps','数据平台 / 企业应用','PLTR SNOW MDB DDOG NOW CRM APP ADBE'),
    group('security','网络安全','PANW CRWD NET FTNT ZS OKTA RBRK S FFIV CYBR'),
  ]},
  {id:'emerging',name:'AI 新兴需求',aggregate:false,groups:[
    group('physicalai','物理 AI / 自动驾驶','TSLA SYM ISRG MBLY AUR'),group('aiscience','AI4S / AI 制药','RXRX ABSI SDGR TEM TWST TXG ILMN'),
    group('edge','端侧 AI','AAPL QCOM ARM'),group('smr','新型能源 / SMR','OKLO SMR NNE'),group('quantum','量子计算','IONQ RGTI QBTS QUBT'),
  ]},
  {id:'infrastructure',name:'AI 物理基建',aggregate:true,groups:[
    group('ipp','发电运营商 / IPP','CEG VST TLN NRG'),group('btm','发电设备 / BTM','GEV BE CAT CMI'),
    group('grid','电网 / 配电设备','ETN HUBB NVT POWL'),group('cooling','数据中心供电 / 液冷','VRT MOD TT AAON'),
    group('epc','EPC / MEP','PWR EME FIX PRIM STRL IESC'),group('idc','IDC / 算力地产','EQIX DLR APLD CORZ WULF CIFR HUT'),
  ]},
];
export const uniqueTickers = (groups: Subsector[]) => [...new Set(groups.flatMap(g => g.tickers))];
export const ALL_TICKERS = uniqueTickers(SECTORS.flatMap(s => s.groups));
export const CORE_TICKERS = uniqueTickers(SECTORS.filter(s => s.aggregate).flatMap(s => s.groups));
export function matchingGroups(sector: Sector, ticker: string) { return sector.groups.filter(g => g.tickers.includes(ticker)); }
export const COMPANY_NAMES: Record<string,string> = {
NVDA:'NVIDIA',AMD:'AMD',AVGO:'Broadcom',MRVL:'Marvell Technology',INTC:'Intel',ARM:'Arm',QCOM:'Qualcomm',MU:'Micron Technology',SKHY:'SK hynix',SNDK:'SanDisk',WDC:'Western Digital',STX:'Seagate',LITE:'Lumentum',COHR:'Coherent',AAOI:'Applied Optoelectronics',FN:'Fabrinet',SMTC:'Semtech',MTSI:'MACOM',AXTI:'AXT',GLW:'Corning',CIEN:'Ciena',NOK:'Nokia',ANET:'Arista Networks',CRDO:'Credo Technology',ALAB:'Astera Labs',APH:'Amphenol',CSCO:'Cisco',DELL:'Dell Technologies',SMCI:'Super Micro Computer',HPE:'Hewlett Packard Enterprise',CLS:'Celestica',JBL:'Jabil',NTAP:'NetApp',P:'Everpure',ASML:'ASML',AMAT:'Applied Materials',LRCX:'Lam Research',KLAC:'KLA',TER:'Teradyne',AMKR:'Amkor Technology',ONTO:'Onto Innovation',KEYS:'Keysight Technologies',FORM:'FormFactor',TSM:'TSMC',GFS:'GlobalFoundries',TSEM:'Tower Semiconductor',STM:'STMicroelectronics',SNPS:'Synopsys',CDNS:'Cadence Design Systems',MSFT:'Microsoft',GOOGL:'Alphabet',AMZN:'Amazon',META:'Meta Platforms',ORCL:'Oracle',SPCX:'SpaceX',CRWV:'CoreWeave',NBIS:'Nebius',IREN:'IREN',ANT:'Anthropic',PLTR:'Palantir',SNOW:'Snowflake',MDB:'MongoDB',DDOG:'Datadog',NOW:'ServiceNow',CRM:'Salesforce',APP:'AppLovin',ADBE:'Adobe',PANW:'Palo Alto Networks',CRWD:'CrowdStrike',NET:'Cloudflare',FTNT:'Fortinet',ZS:'Zscaler',OKTA:'Okta',RBRK:'Rubrik',S:'SentinelOne',FFIV:'F5',CYBR:'CyberArk',TSLA:'Tesla',SYM:'Symbotic',ISRG:'Intuitive Surgical',MBLY:'Mobileye',AUR:'Aurora Innovation',RXRX:'Recursion Pharmaceuticals',ABSI:'Absci',SDGR:'Schrödinger',TEM:'Tempus AI',TWST:'Twist Bioscience',TXG:'10x Genomics',ILMN:'Illumina',AAPL:'Apple',OKLO:'Oklo',SMR:'NuScale Power',NNE:'Nano Nuclear Energy',IONQ:'IonQ',RGTI:'Rigetti Computing',QBTS:'D-Wave Quantum',QUBT:'Quantum Computing',CEG:'Constellation Energy',VST:'Vistra',TLN:'Talen Energy',NRG:'NRG Energy',GEV:'GE Vernova',BE:'Bloom Energy',CAT:'Caterpillar',CMI:'Cummins',ETN:'Eaton',HUBB:'Hubbell',NVT:'nVent Electric',POWL:'Powell Industries',VRT:'Vertiv',MOD:'Modine',TT:'Trane Technologies',AAON:'AAON',PWR:'Quanta Services',EME:'EMCOR',FIX:'Comfort Systems USA',PRIM:'Primoris Services',STRL:'Sterling Infrastructure',IESC:'IES Holdings',EQIX:'Equinix',DLR:'Digital Realty',APLD:'Applied Digital',CORZ:'Core Scientific',WULF:'TeraWulf',CIFR:'Cipher Mining',HUT:'Hut 8'
};
/** Common Chinese names supplement the canonical display name in search. */
export const COMPANY_ALIASES:Record<string,string> = {P:'PSTG Pure Storage',NVDA:'英伟达',AMD:'超威半导体',AVGO:'博通',MRVL:'迈威尔',INTC:'英特尔',ARM:'安谋',QCOM:'高通',MU:'美光',SKHY:'海力士',TSM:'台积电',MSFT:'微软',GOOGL:'谷歌',AMZN:'亚马逊',META:'脸书',ORCL:'甲骨文',AAPL:'苹果',TSLA:'特斯拉',PANW:'帕洛阿尔托网络',CRWD:'众击',NET:'Cloudflare',FTNT:'飞塔',SNPS:'新思科技',ASML:'阿斯麦',AMAT:'应用材料',LRCX:'泛林半导体',KLAC:'科磊',CDNS:'铿腾',IBM:'国际商业机器'};
