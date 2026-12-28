#!/usr/bin/env python3
"""Read-only public fingerprint/collision probe, not approval of any candidate.
No network, package install, hidden writes, imports of Luna or output of code,
unknown names, secrets, data, models or personal paths. Hash only the pinned
public source names and manifest-listed safe Python/Shell paths. Never walk
unknown directories. Legacy manifests may include other languages: PARTIAL
is deliberately inconclusive, not corruption. A py-only match is not a gate.
"""
import os,sys,stat,hashlib,json,fcntl,re
from contextlib import ExitStack
from pathlib import Path
PRODUCT={"automejora_luna.py":"8fdf895532621d8c69f56211ee4c89959b68f4886d6c5342f30e2f20a23adddd","gestor_keys_luna.py":"4f963ec4a26504ffdb0fe39a91669627a1bedcd147c96e2823a0ace200d7d4ee","inventario_luna.py":"f8a844246be5862a7ae8cf6852dbac9eb4d68945d44982be7e156defe1c7edb8","luna.py":"904589b6085d8bb86e07e04e25b51bfb9a8e2bf0b4509a088e163f75cc800d2c","luna_actualizador_motor.py":"2dca2696ba3b7abc3b6809c680befa12b8cf2cd718d073cf690e9f8f6e277c7e","luna_agente.py":"ad264a196bc9b013cad7eefa0182630a2b4a4b0cdc116d1be1c9b5323f2860e1","luna_aprendizaje.py":"a9a975400d7027df52eb37abf3727d88b114bed4221a756b30df465d0cad5428","luna_auditoria_capacidades.py":"823afe6ecea28ab8abd7600816bc1741f56acf179c1ecc01879f2d18efa58532","luna_auto_updater.py":"1a9a0c0f99f2d8739903ad43edd1668328b8bc57aa19e2a7f80ae724e523c18d","luna_autoconfiguracion.py":"6a0b234d9c5b1f4e859808fa89641f6d607c8af572fc65023c5144295a875327","luna_canal_entrega.py":"000730f9b7a8ffe000b5add5a1fe154e9fdd26aed523ee1cfa38161c7e4a2b31","luna_cerebro_local.py":"6a312bb3364530cecaa0a7351e1fd7bef69afae35307712ed9fd396041b73c7d","luna_ciclos.py":"40848cb93296df18eccb18c0f10cb27581dacaaaddbb1fc3a123a08dbd46ff23","luna_cognicion.py":"7918aee60a08ef5bca5c0c729c73cbdb35b09096a5f970e251b97b3d20a2e502","luna_conocimiento.py":"9ac95ae13fadf8b71bf0c49a500ee2835608873c00086f5bf5e4f4b638f964a1","luna_continuacion.py":"5c5e150aba67a6a5275a931c56671166f0e4a913cc5187e86684e02725363d90","luna_control.py":"53282cfb291a81972b3e0fc881fd7f14c3eb735a41de9c5b68b807f3ca9763d9","luna_curiosidad.py":"f59f035d2ede714ab67a7791c49a563b43875acd0634212cf9e04a36fd8e8cb9","luna_decisiones.py":"943466ef52b24766bda17bb24365a048b277108c4281a0c065e1ca8bc13c79a2","luna_divisas.py":"edf40230cb4681e19889a2f8d330ce670707a6bd4057c047ed35a9d8e5512a0d","luna_experiencia.py":"60cc8d521d1a464945b6fdc3b6497e4e5dab70848a61f0bd541672e6a9e5c12f","luna_herramientas_v10.py":"2221ae27c8692646b093d0e37084c0b9e2f5d903b5fdd2d441c5673bd9753c3c","luna_ideas.py":"07af1c0881a219ee2be3e7f476c84a5d1dfcc77e06ef4a47333be5c34708d6dd","luna_integracion.py":"1d87113f3eb59edf40928262f116b9c1dede9926250553493f2a60c9a5245ab5","luna_master_system.py":"1d51dd775ee16d1460fa4bc812f11f8ecc2b79f437594601bc07d4b463bbae97","luna_mejora_continua.py":"bec92af46b8d2ca485592d1a211d8a7569f3edad69a05a46f9922928c6dd37f4","luna_metacognicion.py":"3c58637750e0d48c4cbf8c85cff1c72eaad7a5d84fb6152b08143b3bd287cc9a","luna_navegacion.py":"45fb76a8c8f21edfb39a9ee221e18c4d92f0e86f93ed9c9489fe9de3e4c17aeb","luna_objetivos.py":"d447da58056c74ec12d4c99c10535475c9de7b3f657be56fdba23aa2dc5f5b3c","luna_ocr.py":"2a7cb8330d674007b8847f319fbedbcb0a872e28fb9f56e6d97d1736de32d2a7","luna_optimizacion.py":"4db8ba0d8818deab0849e97cb6c96416f18c78780aec68f33ff27d79b81510d0","luna_prediccion.py":"c8a54724e487cb2fead4ea939101ad3c12492f62175374322112fcd68d8b407b","luna_recuperacion_datos.py":"bc49ded26115fe245684f2f03448912eaaa17f472bb874489298b85e26e3808b","luna_recursos.py":"f20425977b247c98640a545cc8cd313df1679dbbbe05ff6c503ced3301792fe9","luna_relaciones.py":"7b9e0d2c6bc1fac97cd90f173c3018de412a16be28bafcec01b8246219e1966c","luna_reparacion_segura.py":"245dd0f364315965fb82a5777f19a2b229492fcefec2e24447b7233629648db1","luna_reparador_integral.py":"3a0798cc793d94fe875fa8a3726c9d4505576c87df74a464bf7e4b80c2bdd365","luna_resolver.py":"03f27d893383c6bcbdac5e40876007a0b29b64ac34509073e2435ba2baaa1d35","luna_semantica.py":"f8f2a5547944542be17164c9ac9de69c95fb1dc7083ad67ab042bbf0b2818074","luna_sistema.py":"0c938136d2c0e1d7cb49a70a3854ccff44aedbccc031e0e00e5078e65ad213ea","luna_soluciones.py":"c887962d7e8f99049e69660446410d2a4fc35de1c1a9f67c24cefc29effdd6ae","luna_texto_web.py":"f5dc6576de027dc50fecf4f8d42f5f5b1d7ed727049b9b4a7a91e9f2d6db94b6","luna_verificador.py":"9e958ecb70ff610b3628425727f7adadf583b251da2776e96f14491282fea9e6","luna_voz_local.py":"515757a58679c078d3adcadaba1744bb0b279976351e08eea48068aae3180be8","luna_web_avanzada.py":"8f98eb1e1417deb524c6fb416304787229959bdf9bf1ccdf1486f406ebe8825f","luna_web_real.py":"dedb2bbf80a2ef8d660d9495a2201f3ac72547f3d10e987d92506ace3bb040f3","memoria_avanzada_luna.py":"afd88312e82df0d29af44461ff9df31f31d8fd791f2e5f8d4d62b144e6abfea2","nube_luna.py":"feb1d0ac28b6e6d490dc61c16199a51cb1863c31ca189da925faab97d7db2f1d","poliglota_luna.py":"2618d5c8910da4077aefd51608f316e1c0293355f5ec3df7a05e951be8602a82","sabiduria_luna.py":"c5f02c1b2ea3cee7db63bf1b7b505413c3ae7f520e211b38dfa71752e229fd31","telegram_luna.py":"b5e40334be8faae3162792cc6f72abf04d43d3869f125844f0ba2afac54ca808","viajes_luna.py":"87e910d7948da9c3c696031312fa9dd0f03f080b1cb0b057a30585b19c6e2d75"}
FIXTURE={"test_automejora_luna.py":"b9206cda6139f11c718bb3a5c7162593d28ff6eb18ab70856992e565ba4c8a00","test_gestor_keys_luna.py":"fb648a9cd46ba66625464040e7675af00a1f4fa3723e0da1ea5aefa0ed836949","test_inventario_luna.py":"0706e10d034f5d0a3bd45d3aeba12c81188963b9ba0133886ee379df1b276c3f","test_luna_agente.py":"b84fd58f9ea656a4e8bb76909068c6b5929ed885ce52102874f43957befe8c82","test_luna_aprendizaje_804.py":"c5094110d62003e73c986e70e1ca74bbd69b826d0f23f361ea590c12fc8d9c01","test_luna_aprendizaje_814.py":"9b73a555420c1da2ccc8af76ebf6cd37201510d46402deb2ac0cf0fe4dbbdcaf","test_luna_auditoria_838.py":"46cc1040a75abf62815bdf8e7b46e9c377ec7116423e02559c8e905d91cff346","test_luna_autoconfiguracion_842.py":"4f97e5d05d6f9bc8fb19222e0853ca31dd1020bc4d7bd45cb2f50d87a1e7152a","test_luna_busqueda.py":"91ffee72fde8e54ed73dd4303d60f42aadf72c1da1948e8fbb023d0b8d24f2e6","test_luna_busqueda_835.py":"8d06134b9c20151cb137af4bab0e604c33f7af6efb19e099ee7b4fc425e379f5","test_luna_canal_836.py":"9a2c535661e2fa6c5bc3c1c5da435a67c505c51d72b6ef4934b4d421ad7dd571","test_luna_canal_control_837.py":"86e6e7a589bd06d2535cd2c53bcd73425c29225234f9c2e2a27acebc1702c79c","test_luna_cerebro_808.py":"0e8868f0ee3440cb46a2d5efa10e4f807f84de7377ee143b045429bd063f0914","test_luna_ciclos_816.py":"14a5f88161fe6748172a70d665c7cdac222d0c21ccbab44ef0168ba36787f25c","test_luna_cognicion_813.py":"cc6b849de92a32c4c89323b72b33833caa6608b26655f6a8913484e8c1d9996b","test_luna_comprension_web_833.py":"5fafa7f01786635eca665a423127fa8bd509650d5b3fdd2caf96257913c19eaa","test_luna_conocimiento_834.py":"ae760716a109fc53e99bd36dcb07120c6028e5046e84e9eff8b9f7019d001aa7","test_luna_continuacion_818.py":"ad1074e9bcdcdaed56607dfa54d5f554abc1eb3efde1974a38f2a6e436e50903","test_luna_control.py":"9fc5041d09f9455a939340867c6cdbf3ba3d08eb2010cfe71ec0e8be97a0fee9","test_luna_curiosidad_820.py":"114d5a68c222433a5aafbae5c318cb6927835ee5f2cbf6845a2334ee5b1ff8cb","test_luna_decisiones_817.py":"e22369890226ed58d0975ed440ea42deb9f4affb7a49ec4c0f95c0b11818d7b1","test_luna_eco_811.py":"a4440f51dd17a3a1ea957079757a4b58ca9f6496a53a032311be5bd856e5164d","test_luna_experiencia_815.py":"5e5859a4e55302a6a5a22696ee5e520e874cdbd72b625e5e88c9f53a6235ae47","test_luna_formato_829.py":"6937754a12d64fcae1a589a93f20ff06c9847421cfe0cd055e50af9eb85db540","test_luna_fotos_802.py":"413730381976a6d7811672758694408767013a28f7e7d4b9f2e660794d146221","test_luna_ideas_823.py":"321fd5a496f0c3c539d0c146ab13b4bf6466c8d317a8945a379b68e8c9045243","test_luna_identidad.py":"ca0dea96f69ee4530c684330d63141407c7294f5bc08721544a1c0ef2bef568e","test_luna_integracion_801.py":"45b80115a60f67c599f678cfb1ba45bcc6f93152eb32cd5a318ba898edd7890a","test_luna_integracion_825.py":"0ddf3e2b2f826e44bebe675fd8642ee0b429c3aff863fd9236687e32965b608c","test_luna_mejora_839.py":"d9d919e13ea29adda5840c75b6abe38433c8bbe3c8a3c37f66ea873972e6abbb","test_luna_metacognicion_819.py":"ccbe504bff9dc4a04da60930872b7979ee7371bd4c1dc385da0687acbe71f846","test_luna_modelos_809.py":"2f842ea8e299b13a324b64f1e73c8c72edaaabd4e5785b6d3ec5c58fcdedff38","test_luna_navegacion_807.py":"b0c13a41795549e0afebf382ebd91841a179f3a0313c96c9697691cf220683a3","test_luna_objetivos_821.py":"b781e3abbadffe85a5cfd871d18f879c57b662ea2fbefcd961745ece015af01a","test_luna_ocr.py":"5931a82b7596f019cee48e9e7a46d64c73324e23c20a4ca2eb3b5d771d9d1b13","test_luna_ocr_840.py":"f012caac233ab2d37c36899bc64a777e0aa60d9c32a74890589a04f85cad05d5","test_luna_ocr_841.py":"c78b9cd677e45d135754ef119b11a269508109c914263603a09e4d06515cb79d","test_luna_optimizacion_827.py":"fc95a8907bfd263609300da2af6f4403c1122509d5469d9f62d971b3e0f9bf22","test_luna_prediccion_830.py":"1bff7e39e173610ddf9586a4f5ad6a9d5fa937506a063b18b6b676214ad4e5f9","test_luna_razonar_803.py":"70c32579905fd078ead380f314e5ade129543290cdd38736bda98d37cb4cfa02","test_luna_recursos_812.py":"80b98a6224f87048732e5da46d5a1a7652a66dcf76623d28cd62be8eb0ce697c","test_luna_relaciones_828.py":"a5e2e4683eb79cff22ed172b5cd829fd44a4ae6eee7fea68de5b2710d2b80696","test_luna_rendimiento_810.py":"8e62e6fbd1a98ff924f29345f9e85efbb43c4a46c45273290fe40fdedeb4c3a4","test_luna_reparacion_826.py":"8af22301eb913b1bfd12fcd7755ee1f0f46efdc6332cf084e42ea5d6147c4708","test_luna_resolver_822.py":"4c8b962d5c60a4381fd1398e773ce6b04b6f31a6c26d052c195957410aed15aa","test_luna_respuesta_806.py":"baeac3cb0dc9735d9ecd01adc323d139d44c4f37935e3eaf310f98276bf94922","test_luna_semantica_824.py":"a405bd6b9e8f69f216ba88e4297b45273aaa077b57f5331cc7066c7761777964","test_luna_sistema.py":"71129f6dd05fd7066cf5bf86306674fb75499faaa7d5d3a5784d4901cd6e2265","test_luna_soluciones_831.py":"26cbdc39492cbf7c7da2c12d84516f636b4df358b77efdcb92951f960e26e0fb","test_luna_v10.py":"7df14cc1773f7f1c930bf6ec1814795a3c10bf380286c3cf9f7d9083c829775e","test_luna_verificador_805.py":"cba3c7a9e4a38b4186f1cdb6721a549ac2706560b7d0e87bfd550b22628c3366","test_luna_voz_recuperacion_843.py":"bb8fee6f7b99be3264eef0f87a09290512f78c3dbaf8ef79602ba17017607454","test_luna_web_avanzada_832.py":"15b8b468f3746339f1aefaf86ca320f6b7154ef96d45a0dbadd8655bd8a86de9","test_luna_web_real.py":"7bc71d9e82bfdb5008c149b5143a8161977c83dc9a5dc5aedc0cf0c4e5f4999b","test_memoria_avanzada_luna.py":"1a216d439d72e2f8d27c188d57b26547a970228226f991db8cb49c3e790a02c0","test_nube_luna.py":"5ab78a4e82266095bf7c44f0cc97377afe4ee400be6168c73d8dbb8224dbe4b9","test_poliglota_luna.py":"e30e215a28b122508e9e7e768c8f09ab79bb7a0da44dc44472047a83b966777b","test_sabiduria_luna.py":"cc3db6845acfe39abb0c80c826bedd040b8c6744a610218aa37a7e37f9ebc964","test_telegram_luna.py":"081c55ca4c2c11aa7f0809995f0508e62c8731a9a068e63d6dcfbbc7dd1a032c","test_viajes_luna.py":"a1682d65e7994383b4f6f84093418e852f1d6d81efe9ba41c508a8d22ea4b631"}
CANON_DIFF={"luna_recuperacion_datos.py":"8e2a0d9c8444c079cd4a9e19c45ce4d40ff3db8c4a01b963cdbc53f258399495","test_luna_voz_recuperacion_843.py":"1db8bb751b9c7cea937002d32691143173e43dd9ee9ceedd22f154954787284c"}
CATALOG={"gestor_keys_luna.py":{"11859fe55282d58e4d9e6dedeb1702c635c64905be85ceaf748eb9986895645b":"BASE_LF0","e38096c38341926faedca80009be78510453153018a495eeade253d3f1d4939c":"BASE_LF1","4f963ec4a26504ffdb0fe39a91669627a1bedcd147c96e2823a0ace200d7d4ee":"BASE_LF2","3f5b2d5a97248a8bf3ff1e840a4d2c23a0d46adaaeaa24c2eaec5eafdfb5aebd":"BASE_LF3","038a9ba0a7571727898a2981a6ff97b536960212ba7888f2802c89ffc25077cc":"DESTINO","1de05efc5fc5f792475fb78713e3142532f331cb2bffeba53f1a7d5d0cc269a3":"ALT_40f41f1c_LF0","61390dd8bf4b1e843a251febcb8793f05caab3efa6cf1ea1bc5888a6e7e69e8b":"ALT_40f41f1c_LF1","ee4650e4814b10c1a7cd5e9ecadc071fbc5336ac5bc75e23f2143bd167250281":"ALT_40f41f1c_LF2","27e18c575168a68841b01bca42897f58a81d306ac55dc81b13af1c40d1ae2e92":"ALT_40f41f1c_LF3"},"inventario_luna.py":{"7bb336138c3bb3b1c412e9f4e6be67a9b314972d797d12b9f41c6d75b903ec20":"BASE_LF0","db2b1fccfc07f21d45c11efd296da36a3103044520036350a0fec02315371456":"BASE_LF1","f8a844246be5862a7ae8cf6852dbac9eb4d68945d44982be7e156defe1c7edb8":"BASE_LF2","fbbca012d221fb55756b46ee2f9b12d69599a374eef06b9fd8de7e27ae74621d":"BASE_LF3"},"luna_master_system.py":{"3a67bd149db048116e7bfc404636177d7ca6d80cc7bc21dff006ece6a6e55f92":"BASE_LF0","1d51dd775ee16d1460fa4bc812f11f8ecc2b79f437594601bc07d4b463bbae97":"BASE_LF1","a5fc8646b4282f98301396a3cf8d6309c0bcced18ae597350fd70d8dc13f785a":"BASE_LF2","b6b3aa8ea445cdcba54130c40b5170b904275a557756ff786346648a7d1e0c28":"BASE_LF3","da28e36ab0524650fb4a955227b0bcae2c3ef50effae343a445857789d8d14d2":"DESTINO"},"nube_luna.py":{"110f48a9d24af7b295ec576828e32cdec4f77c1000b3e3791eff0f8e7fb8ab9e":"BASE_LF0","8363407191a8cf8d6633894a03924266829f3e51daf31221eba6e03b0a14de4f":"BASE_LF1","feb1d0ac28b6e6d490dc61c16199a51cb1863c31ca189da925faab97d7db2f1d":"BASE_LF2","b71651190ff169a950d7757c0ba9216f92f6cdd78ebbbb9839b0866e5b0ab2a1":"BASE_LF3","c0ff5adaff8beb24eeef90702afcd8f4b97d6f058a011b0e813fcc46fecabc6e":"ALT_2098734b_LF0","3e4907700d4eeffb47f513e2cc3478c8374f528d08a3321b0a1a44b9bb7abccb":"ALT_2098734b_LF1","9a8681f3e9588031a089e7c5cfc6e59eaab118479cc6f82ed8dc5f5f9776bfb5":"ALT_2098734b_LF2","4821c15ceb5b30d7562ec437570eaf5219e35796ace7aa75a79f54ae32519f35":"ALT_2098734b_LF3"},"viajes_luna.py":{"bdd80c50542b27d23991cda8b54759b5de08796c122e92d90dc8c32a3e16c1a9":"BASE_LF0","8945d440f6c6414cd10cba84383aebaafa67ab9748e4728c272c33124303c22a":"BASE_LF1","87e910d7948da9c3c696031312fa9dd0f03f080b1cb0b057a30585b19c6e2d75":"BASE_LF2","bd084606bfdb3d62bd8cfab4e913501f26c5f544017a506eab39002423b013b8":"BASE_LF3","e30962918d039acfedc844e54f76d3712a48d1b9d7f16bfa7e9889920b30aab8":"DESTINO","20206f433ab8df9e34acd1e864696008a1388ace7c58c0c88e28232463b22e11":"ALT_7a3243fa_LF0","852bbaeb642587dd71b35e96fee2c9167ee67b5e2566c8270f29cbad61d941bd":"ALT_7a3243fa_LF1","0b8a129733afaec48f835d2e7c4e93fc6c0c41d531b980bde339902565dddc98":"ALT_7a3243fa_LF2","cdb9794d5d1030057c337b4c59e8a5a437eab6be76ce7068c1c9c5c9f0da6475":"ALT_7a3243fa_LF3","3bda216b093a23bddf4f49df9b65dfd74c1b7edd80f2f4d4f5f84ddb585e059c":"ALT_bce7cfa2_LF0","b7f17ba9134c0dba91de2a2bda8204080ee4ebbc16a9fb454f9b0e5d10e7462c":"ALT_bce7cfa2_LF1","f4919c264b08bc69d2a821fe9d2d551fd5aa1fb53c03d1974e8716ab57f08cc3":"ALT_bce7cfa2_LF2","93eaed7760d0e274c7a741b775f6cc24f44dbd078904f99dc1ddec297854156b":"ALT_bce7cfa2_LF3"}}
EXTRA_CATALOG={"cerebro_local_luna.py":{"5f73de62a4e52ac177face2fe4b0f37b2eb7414be6af98234aa740eeb0a6f802":"PUB_8b1a6ae3_LF0","ca2cbd3ba7e52a9c9f0532760ee81b1f5d85b81345aaee5247afc4fda1aa387e":"PUB_8b1a6ae3_LF1","534af8308240967ec65b823ca9e8e2c995fabce26a90a60dbbd7f9c5582098c4":"PUB_8b1a6ae3_LF2","2793abfde25225ea36795b3b39f7f77de0e8542f996238a4d1e39fb19974e57c":"PUB_8b1a6ae3_LF3"},"comprobar_termux_luna.py":{"19d6887c204d01013c99ec964bbd7e02c7b5056627cbc6f8778dadab753b612e":"PUB_8228ffd2_LF0","72d56a285ef1afb3690ea3da8f02968783ade17cc10a21de9c36b0c7aa7f73fe":"PUB_8228ffd2_LF1","aca10b647d6a639213c7ab2b11ce5c92a48bad97d0930e932bc6329dd0dcd73a":"PUB_8228ffd2_LF2","89aab126e92973b5247f4816a9fa5521df142ef70136651eb4e52791fce2f61f":"PUB_8228ffd2_LF3"},"instalar_puente_luna8.py":{"419e32e5148f241b7a5a740059056a2b57f91dab9cb6074c70c5d0ed153c5d20":"PUB_63382f56_LF0","c9fc0bab3575c064d6d0e98b42cc4c6e597dd24e17c6d324e7953cf5a2ea093f":"PUB_63382f56_LF1","98a27cb234cb41f05c11c5823de867242b1b174d1bcee8c1257bad382875e500":"PUB_63382f56_LF2","f7438a8a887e5a0c099ff99553f0e15289fbe37b856bfb3d6dbf0479cea1df37":"PUB_63382f56_LF3"},"preparar_puente_android.py":{"0b438675bbcd22618786303dcf2f3f14e6e4f45aa2dd9ca24fe7dab503d7b876":"PUB_50e866c1_LF0","0f5b659853c0a48fac7abb6f0efe852b50addc56ca9b16142f6e3d3e1256e749":"PUB_50e866c1_LF1","3bb2a843a1416a68e9b03e78db41fbd0083d06c8f6e846323a4b481027cc17b3":"PUB_50e866c1_LF2","19f88fbe3b16f3a838e4e7f05614b4d99fb4c4dd5316c30255706a6b46fbb769":"PUB_50e866c1_LF3"},"puente_luna.py":{"098f1eb703b01a9f7c96d6f315b76e0e7951dff09353e0eef2343b2b710b8df0":"PUB_9a0eaffb_LF0","d40c41f57c76617a65078f829c8856f35e5efbc1c28fb98eaccddab15a523c7f":"PUB_9a0eaffb_LF1","3403009f07f8e3a8b643939285d5ecfceb1a737b4190c849f37155aad903dd05":"PUB_9a0eaffb_LF2","4bcee83db9d76653d2751091441497b595829a6dab19395e9ce0ee1444752bfb":"PUB_9a0eaffb_LF3"},"test_comprobar_termux_luna.py":{"b5944bf6b3a889e47d59a6024cde3c88644d988d40d2f333102fe69da729e782":"PUB_8459b245_LF0","b56cc35df47e5ccf2f6aad35e3c30a544074d797473a1adc1994c78cc07ecacc":"PUB_8459b245_LF1","c8f9b95832268c831a68ae1c97f11faa3106f3e7b9c05e19b20c8da3ca2f9c08":"PUB_8459b245_LF2","1cf2ed814836407221b8fa95121b94a3d941b440b3fa8d442c3d50974451614f":"PUB_8459b245_LF3"},"test_instalar_puente_luna8.py":{"0b53bd1cf4241fd182bbd6cd94764703379e6b541da76540630523cf165868d2":"PUB_37914e55_LF0","10cbae41835fcfee54d963631c327ad878eccf379737a1f25407deaddb30c545":"PUB_37914e55_LF1","d4563908535e24e89c3b8149068ca78f73b5ee3e739f3899d491d026d356b5a1":"PUB_37914e55_LF2","455f8b16cd4cfc6674a7aa1311ac095bc56632c702f6d191ef69e4c9029a0f4e":"PUB_37914e55_LF3"},"test_luna_oracle_launch.py":{"9e66577499b038ea0875951ca72ef7d174423beac62292281fadcb2591654386":"PUB_f4f47a92_LF0","93fb5bc34424f9ee163ab6974cabedc0b5c3b57613fba3db8914df169db0a044":"PUB_f4f47a92_LF1","ee7f79c581c58611dfb4995a7d93d1112acc1a9983b04bef78a6849a67975b52":"PUB_f4f47a92_LF2","36db67b5daed082df981aa1431d27e7895e1303aeca55b91e540900bf779112c":"PUB_f4f47a92_LF3"},"test_puente_luna.py":{"c464a3dceb04b8bc5bda518f6c1214de7f137c35f4e135e1130f063e22ce326a":"PUB_3f8aa2ec_LF0","b440638c6340bcc98e00a2781e4358eba4b018b23873505f0fb0d2d344852ec3":"PUB_3f8aa2ec_LF1","fecfcdd934a72ec89f834d64c95b2b05d28adc97ae736e5830e868593277dcf5":"PUB_3f8aa2ec_LF2","a00ae297cb613d9493a7e76cb58c0d87fc1d4febbaf5cdadb7ec7d43ba3ee59e":"PUB_3f8aa2ec_LF3"},"test_luna_oci_capacity.py":{"f039fbf48682ea08ac7ae3f16043a036aac72a89fcafe437b3da2d6c022b9e98":"PUB_958eb2c0_LF0","335adc1e6912698871039766d29e20365039a2e1504972064639881a812d039f":"PUB_958eb2c0_LF1","2e832018dde4eb983d418d8bc986c5d0df93548c8d6e3b338ef64adf33f216ac":"PUB_958eb2c0_LF2","abcfc13948a7f8016ba9a140d5a5fe2d9a6fa71b254e77162548e54eef333a62":"PUB_958eb2c0_LF3"},"test_luna_oci_iam.py":{"177e53b5ab92ef5cf716b277b7c8ff9ae9c98bb08de4029228759dbf668940f2":"PUB_93f38acd_LF0","b38a187f96202d2287c551f68efa2fbeab7883af6534dfc524a52847c34241bd":"PUB_93f38acd_LF1","d376899c9c8635433ed68a342e75a5bc2f2e4b4d2127be6e02ed5f8e7e98d068":"PUB_93f38acd_LF2","bad24304d517cd0324b736c5a43e8b08b4e5df8635201a936d6bfda4eda70900":"PUB_93f38acd_LF3"},"desplegar_luna_oracle.sh":{"80f3d84d139c15b4596f0bb75156e3b1d63c0364ffe67c821e59e773c6a175e9":"PUB_e1d42721_LF0","915965854f7afad0e3248bbf64e3b352b1a54b21974996feea66e1f1d720e75c":"PUB_e1d42721_LF1","05cc134f862dc741d810afb4c3704729e4c54d27fcf6917c1a4b32e100431821":"PUB_e1d42721_LF2","e17b140d862870742540efaeb5db57c8c0f6d51835719ae5b92c48acac22b914":"PUB_e1d42721_LF3","2b370ff1ae09f144e7d785225e9e58a772409301d689d9f3444d3af613794311":"PUB_b46255fd_LF0","6463cf7048f9a7d90b0257291e9ccaa3707ca4d393b758c0a9e26283dfc27aff":"PUB_b46255fd_LF1","b3cb0dc139cb78a0f533818eee0775f288139c5ddfdf3c54460db5a17af32b17":"PUB_b46255fd_LF2","c1517decc90b4a5d34e4a9d9ce7b8db4fb91f6bcd3096c2d89891a4d5fd035bd":"PUB_b46255fd_LF3"},"instalar_servicio_termux.sh":{"60fb1d1dfff70378d9ae0a0143c6770abd9347c41252310ef6dd359c8c766b0e":"PUB_23dfa6d2_LF0","3e090cb3ae547719835723d1b7d9808a4df2c789302414a79ba3de96944fd7fa":"PUB_23dfa6d2_LF1","0316da4e06a976eab21abd0ec22f5191bea9baa226805d179c424cd6af0879b8":"PUB_23dfa6d2_LF2","7cee1afda9ca6f4fff9f07d74d7605f780744e75c85db8b5c2e934c2120cb88b":"PUB_23dfa6d2_LF3","e69a921081b7c496657dd05ac00fee7b3d133e123a926971cdddb371e30640ad":"PUB_85130c08_LF0","c80b67aec80523da5842dd7259d58ccabfd9a691ce707fdfc6b9a9a783fcdca8":"PUB_85130c08_LF1","194b56cf54f35fda022f62b3e3c39273c28ed7e0ef78cd38d6c429be9053d3f7":"PUB_85130c08_LF2","0eb4160a1f081a842689b83e9c361634e44481aee50e7ed60dc32ab4ad0b4c50":"PUB_85130c08_LF3"}}
TARGET_ADDED={"luna_accion_local.py":"3ffc81735a95cfd31eea223aabebaec84f8b897c23c3c2fc42c606f62d6e9bda","luna_audio_local.py":"11ef85ec4b556a90149aeab5cc8e6ffad0d3d004bd1e8da883919e1b09cda14b","luna_capacidades_dialogo.py":"c3aaad63927d72830f3958c4fb017ba81a391f2e875014380c004596bc1de342","luna_cerebro_runtime.py":"47fd3bc9919cb376e6021cc4529762cc5ccae208532fe7d7f442156495633f2c","luna_cerebro_socket.py":"e192bf1a77485dd9977dc4383a822268c50bed748994f73102ce15c14a9c445b","luna_comprobar_referencia.py":"d58ed61a015533836536366dc7e1dc34a44d13f4e22228a31633c56faa3de87b","luna_conversion_velocidad.py":"9040f2f894497cb0c7cb6e837f8eed6d5f5862c16e112e96c87f13b803ffe109","luna_entrega_telegram.py":"56df0aa24dc22533ab01067c7bf753809e97f4b60dc1348ffd0668101a059214","luna_estado_local.py":"9cd329ccfaa4016fcc3c6cb6968a024ad7940b1b5afbfd8a85da2450b6d66719","luna_evidencia_chat.py":"648f9ab15cca8003133c31de79a3909fd3a0cbdad69591f101980da4b6eb8816","luna_fotos_chat.py":"b42e885b3f9ce6917ef8a50f7ea9f3e70b98821a2b37b8aa4270b362ca770dfc","luna_github_releases.py":"648ae3c6ed1914c64b47784d75364874192757023b5d0111058e67d3bbe75070","luna_historial_guard.py":"76b1cd40adca3161075ec61bdc0aee665d068135b07835c18026cd1f534a883d","luna_ingreso_age.py":"d23c844e59fbf192d82554f6091bda9b1e4401013fd7cc086316a6fba444f9e1","luna_ingreso_local.py":"ef8507b946a5d288636291c02a99b966d4cec8be3812b0188dabdeae0e9f8d6d","luna_ingreso_privado.py":"879f81ceaedc5e1f6c993577e615356e34a915582d2088d42fb838225c49f191","luna_ingreso_recuperacion.py":"5a0981ea429a1c6486d1c8118031bc575a83e30caf50f3333e7c5e2ff46f8fe3","luna_ingresos.py":"912a2757bb908839622591b1876232160bfc900e7d997dae6b9401aad7f34dd2","luna_ingresos_integracion.py":"13501aa5a37785ade631e45ad8d4a6c3add684ab673c7c21540e3b5ae7647455","luna_navigator_js.py":"6990341af28196e40cc1072c44701413d5d7dcc9ba7092825c8650a9f49f5bdd","luna_objetos_local.py":"608633bce9d4ffa83a0bda0cda335c0e201d672418fbc28874f4ecae24765ac8","luna_presupuesto.py":"905ba7fc925125467486a75e750099271e11396b0c91c0806c5df74fcdb1efb0","luna_presupuesto_dialogo.py":"2e1403db6fbfed0f1fbc3cea79c2ebf11e66697d1f2f72b4e4eabaa16e622adf","luna_producto_jsonld.py":"83519724ebe9e31b1c7eca0f0247fb466bd0a708fbb28fab400cb6dbf212e245","test_luna_accion_local_qa.py":"fafcd70fc83fe9935b82d238b8c768ea4deab76bd22bdbbe6783ef9a737baaef","test_luna_actor_context_qa.py":"0a15b5b27d2ef88a39e5d84c545977e2daf4de2c826a112f13d6b382a36319fd","test_luna_actor_evidence_qa.py":"7d20ae714b8a465b5b1a0a68dc1beabefa86f31cdeb22a6621bf5c7186296e44","test_luna_arranque_sin_proveedor_qa.py":"ca4d4c42ff6f21e0b47808f44a43b380ed21de09370a6f4756cb83f35f87a5e8","test_luna_calculo_coloquial_qa.py":"e57282cafcc186dfa1ecb0d1690b6eccf82889855f42c1ca5079a0c55248326d","test_luna_capacidades_dialogo_qa.py":"e2e2687d1634076420da8e82feed1e1c2d4032b20b8b8b9d7514baa60ec41155","test_luna_cerebro_framing_qa.py":"c66f520160da4ef69cd52eca20f8a1df2abb98e78e9ead8e4fb21db292424333","test_luna_cerebro_protegido_unix_qa.py":"a18d32ee85f2773ed14a688ef292397f91a8190ebe02105cd99cfa151bb1b532","test_luna_cerebro_runtime_qa.py":"717b0c92e540b69a3768c175e3f49b32964e46b12a60bf71b27270f500777860","test_luna_cerebro_socket_qa.py":"4484a308c3679555b89591228d800e0e2adb16cebf13dc20694b52c4a278397c","test_luna_compat_coste_844_qa.py":"cf0a40bc60dc9ae3f701a0b7251392386cccea93d164b06ddf9f3d460d2bf8de","test_luna_comprobar_referencia_qa.py":"67b7c48259c61bc8ec8c161a3f1bc85dd5aae495f209d90fb57b7bc0d5a2e359","test_luna_correccion_campo_qa.py":"fe36b27464b2c01aa3d7b596eeeaa73ab2135bcdb8e25ad5edaa66bcec5b47c4","test_luna_correction_atomic_qa.py":"6f5adda3260916674d8fd22051aa5a4093c2f674b3ea4ea58d10f7e210484aa4","test_luna_coste_busqueda_844_qa.py":"c18d3f44db762e0c91511ea124ecda1da6f907660e2631e3105676a4aa163898","test_luna_coste_transporte_844_qa.py":"9cfc366ae1a8c608f39833e39058c80dc2fcbf70594d282e8929d70f567bed62","test_luna_definicion_anclada_qa.py":"0944a44e7ae69e01098615296c08490563b05c36d560825ac2b1c4d2d5280c1f","test_luna_divisas_entrada_qa.py":"56118f27942c5cd39dae1322d3dca459963368b30790391d4e1c4f90c67e2366","test_luna_docs_public_844.py":"563bd61914f51e58c0130e0c82b424ca78705e274caee4801ca55ee86205aea7","test_luna_entrega_epoca_qa.py":"effbe449077119c716e23967c7bd5b7d1a75a9e744059aa384d4bba92d972c2f","test_luna_entrega_recovery_qa.py":"39e3ac0f23238230d452f20c725fbacaf5397f7ffe04eb501eab75b447af7f62","test_luna_entrega_telegram_qa.py":"0856980ae840872695a2a0559105be67e6faff11f966b6652b41aa94d043c7d0","test_luna_estado_local_qa.py":"7990a9d88ac542b91aeb455942cd917a0f3e0ba9f6717f291bb4cd5faeb6241f","test_luna_fotos_naturales_qa.py":"5592ad0dde3e45206fa5c5dc34047fce723ee6c19e767d4e687f7ec824d42aaf","test_luna_groq_catalog_coherence_844.py":"501a9c6a58f8c9de9a655b7d28ce5a6c7ad4db09594deb09e221ccb05aaff6c4","test_luna_groq_eligibility_844.py":"4efcd8dc7afdc5c34db5bd2c983ee1fa68d67f2f3e6f8285d1d8da6ad970a465","test_luna_groq_vigilancia_844.py":"e4a0d13885dc29643031cdec7aa1165281d891543a01fbde7bd45c0a08cff05d","test_luna_historial_guard_qa.py":"0f2909f7126900fd899577e24fba7872032271d76d2162ad193dd813bc44a3b9","test_luna_html_oculto_qa.py":"a3d6510e9adab824d51cc4b791628cefc16ea0189cb9d1cfdef6b01ac5591c66","test_luna_ingreso_local_qa.py":"ba7ed46f67d6fc7b97a4d7f4b36b7d74566a0e75c9d6a44117dbfa63f35ec724","test_luna_ingreso_privado_qa.py":"283dff9e620c7b10230a54688afe0f43e252844c97e95e3ca130c2d17e8f7bee","test_luna_ingresos.py":"bba9b7e0e0077d7349498230eb25c29ec554617b4200c5a6d07545ca897f6ee6","test_luna_ingresos_aprendizaje_844.py":"751f26fdc5e4e8adab43508d8bb5a17762344b9749b1c984fb35a182762c1681","test_luna_ingresos_backup_844.py":"dbcbef56839f0862fe4dc5c639ab231fb88bc0e06882e915e2aab5680dbe3c36","test_luna_ingresos_clasificacion_844.py":"e51d3d13ad415f97892e3cf8af177bf2e800846671d5625c67a0535c31285ffb","test_luna_ingresos_clock_844.py":"49e129c0afdc9bd0f6406088ea357efb9cd17d14e6f632276292fe41c3bf86bc","test_luna_ingresos_conflict_844.py":"0ccc70a2d35482604532f33edb9e4899eb790c8d9c681d9d9dfda0116aada869","test_luna_ingresos_integracion.py":"137c41347b032b53c15a6fc1a35cbb744b67123b1a951ffa365d84b49a344556","test_luna_ingresos_integrado_844.py":"46e1f63ad7d8a216bdf775a201d1fc4f9d3ca0b126e210f044b268da3bbbc50f","test_luna_ingresos_pause_844.py":"e70151bb971a9f66473593cfab42e93d407a6caa0a35b47bf5eaf940dbe2f7fc","test_luna_ingresos_snapshot_844.py":"5dc459c5f32bf0909fa28a7bbc8c00c5cffae1186ef41df1c0a82885bc0bfc62","test_luna_ingresos_storage_open_844.py":"6aa5138d26e683a4846533076e729af7f7586429ec11e17ed3a509848d446496","test_luna_ingresos_url_path_844.py":"45a522e7ec5b62399d303e2e9e236435889a24940a265c47ef83bd7d1bddf7ef","test_luna_ingresos_worker_shutdown_844.py":"f4f3d8e187868a88fb818bbf369727ec72966f283f396b693ce4206290994041","test_luna_keys_redirecciones_844_qa.py":"d7d99c81a4cd9a8bbf02921c6548f8e0ea704b9cb17883219a38602a8149085e","test_luna_legacy_memory_privacy_qa.py":"443a07f42cd71c77bc49d8c15a78f0203f87db6cc2d7eaeab46d40d8493c63eb","test_luna_limite_respuesta_documental_qa.py":"5c71bd9931d1d030b5a5ca18c1a3f21d04e2216cc183815d8b98c2218cf31396","test_luna_navigator_js.py":"1da91eeb8f1fe38ca7218bff2d78d776addd0b46da9372d460c6089f93d59643","test_luna_navigator_privacidad_844.py":"a1b2af2e23885cde08526b4d9fef7ffd541662e25e0033639a800fe09fa30e6e","test_luna_navigator_qa.py":"f83d86eabebf326c1a23a5d28702bfe7a41d00dae2d6c447a1a96cdb9c171bbb","test_luna_objetos_naturales_qa.py":"7ba069351f1c9b26b46e53ab798d19d66492fa0b6449531c0b07709adfb857cc","test_luna_presupuesto.py":"e579fb2cd17a34f5bf3ec1ae0c73ca586cdc50697cc98eb6dc937a67d67d2208","test_luna_presupuesto_dialogo_qa.py":"fc0bf26b4ee4241bbe37885a0031d530970d0d790082a786955dc4f73dbbf8d4","test_luna_procedencia_qa.py":"37b6384f3f611f5896b24cc31a3ae33f06b8d57f96ba7c7b0d8ef49172d1c880","test_luna_producto_jsonld_qa.py":"d6f3f31f4528fceb9e0b0f3637286ea1b491a9382572fa417a781510edb05b90","test_luna_recuerdo_literal_qa.py":"e5777c99309bf7f7f368a65b6ddc7402d91f7242064dc244dd88eb6dedfb5804","test_luna_recuerdos_ingreso_qa.py":"8873e88193c4dabb0b39dc7519307bb32b8d11f2e73441554befadf0ef0e442c","test_luna_redireccion_malformada_qa.py":"adfc2c4a4deff40f1c4c1ebfd894457b28900ab731e6244751ba2664f5eb34bc","test_luna_referencia_directa_qa.py":"684d817c9eae8478c1ad3a1a73409135ba732616cab413326de853728627d089","test_luna_referencia_guardada_qa.py":"291a0d6dea421a67f847629246a7e20c53fe72c7b38bcfb3418265b378c909e3","test_luna_scope_evidence_qa.py":"f21feb3e76a1aad60662e5d01f33bd83bc889058485af4c22d2ea1f492d56516","test_luna_search_resource_844.py":"dd42974e879f13794d1b01c3feecda0897da50aeec884c47809f310d3100af30","test_luna_socket_tmp_qa.py":"8c7bddd096aca781a403365f2c77af0881672fa1d2a647851af8be2345b6375a","test_luna_sonda_cerrada_qa.py":"bcd117256f4bba0003cbbbafc7229396d1591bea290f6c38e54ddd627c2baa39","test_luna_status_evidence_qa.py":"009a12ead93f7b7fdb001bce0535be936218ccb71628b471aced7953b992068e","test_luna_telegram_reconexion_qa.py":"10c0225a1fca822567522c86a1d764364d6efcca6ce2d93f73ce1128a72c0d1f","test_luna_transporte_844_qa.py":"fadb2b0211d790829cb96eaf9ee4885e663b23c7db893328c4dd33aff57535ed","test_viajes_coste_qa.py":"88941043e6813c6950738b3d060b932def9347a99c247d00b6da65d6ba15cfc8"}
DEPS=set('sitecustomize usercustomize __main__ __init__ requests urllib3 certifi charset_normalizer idna httpx httpcore h11 aiohttp PIL numpy cv2 cryptography pypdf bs4 lxml tesserocr dotenv flask fastapi uvicorn gradio llama_cpp setuptools pip opuslib soundfile yaml toml psutil netifaces'.split())
PREFIX=Path('/data/data/com.termux/files/usr')
HOME=PREFIX.parent/'home'
MAX_FILE=2*1024*1024
MAX_BYTES=32*1024*1024
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')
HEX=re.compile(r'[0-9a-f]{64}\Z')
VERSION=re.compile(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\Z')
EXCLUDED=set('build dist node_modules cache log logs resultados target tmp vendor __pycache__'.split())
PRIVATE=re.compile(r'(?:^|[_\-.])(?:env|secret|secrets|clave|claves|key|keys|token|tokens|password|contrase[nñ]a|credencial|credentials|privado|private)(?:$|[_\-.])',re.I)
class Invalid(ValueError): pass
def digest(m):
    return hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_uid,s.st_nlink)
def owned_dir(s):return stat.S_ISDIR(s.st_mode) and s.st_uid==os.getuid() and not s.st_mode&0o022
def owned_file(s):return stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and not s.st_mode&0o022
def open_dir(name,parent=None):
    fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
    if not owned_dir(os.fstat(fd)):
        os.close(fd);raise Invalid()
    return fd
def read_file(parent,name,limit,budget=None):
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=parent)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno())
        if not owned_file(a) or not 0<=a.st_size<=limit:raise Invalid()
        if budget is not None:
            budget[0]+=a.st_size
            if budget[0]>MAX_BYTES:raise Invalid()
        raw=f.read(a.st_size+1)
        if len(raw)!=a.st_size or identity(a)!=identity(os.fstat(f.fileno())) or identity(a)!=identity(os.stat(name,dir_fd=parent,follow_symlinks=False)):raise Invalid()
        return raw,identity(a)
def private_safe(rel,expected):
    # The pinned 112 public basenames have priority over conservative names,
    # including known public gestor_keys_luna.py. Unknown entries cannot
    # bypass the path filter even if an old seal lists them.
    if rel in expected:return True
    parts=rel.split('/')
    return (len(parts)<=6 and all(NAME.fullmatch(x) and x not in EXCLUDED and not PRIVATE.search(x) for x in parts)
            and parts[-1].endswith(('.py','.sh')))
def path_read(root,rel,budget,expected):
    if not private_safe(rel,expected):raise Invalid()
    parts=rel.split('/')
    with ExitStack() as stack:
        cur=root
        dirs=[]
        for part in parts[:-1]:
            child=open_dir(part,cur);stack.callback(os.close,child)
            dirs.append((cur,part,child));cur=child
        raw,s=read_file(cur,parts[-1],MAX_FILE,budget)
        for parent,name,fd in dirs:
            if identity(os.stat(name,dir_fd=parent,follow_symlinks=False))!=identity(os.fstat(fd)):raise Invalid()
        return hashlib.sha256(raw).hexdigest(),s
def list_names(fd):
    found=set()
    with os.scandir(fd) as entries:
        for i,e in enumerate(entries):
            if i>=4096:raise Invalid()
            found.add(e.name)
    return found
def code_names(names):return {n for n in names if not n.startswith('.') and n.endswith(('.py','.sh'))}
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise Invalid()
        out[k]=v
    return out
def invalid_constant(_):raise Invalid()
def manifest(fd):
    raw,s=read_file(fd,'manifest.json',262144)
    obj=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_constant)
    if not isinstance(obj,dict):raise Invalid()
    version=obj.get('version')
    fs=obj.get('files')
    if not isinstance(version,str) or not VERSION.fullmatch(version):raise Invalid()
    if not isinstance(fs,dict) or not 0<len(fs)<=600:raise Invalid()
    if not all(isinstance(k,str) and 0<len(k)<=768 and not k.startswith('/') and '\\' not in k and all(x not in ('','.','..') for x in k.split('/')) and isinstance(v,str) and HEX.fullmatch(v) for k,v in fs.items()):raise Invalid()
    return version,fs,s
def path_snapshot(root,rel,expected):
    if not private_safe(rel,expected):raise Invalid()
    parts=rel.split('/')
    with ExitStack() as stack:
        cur=root
        for part in parts[:-1]:
            child=open_dir(part,cur);stack.callback(os.close,child);cur=child
        return identity(os.stat(parts[-1],dir_fd=cur,follow_symlinks=False))
def lock_existing(root,name):
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=root)
    try:
        s=os.fstat(fd)
        if not owned_file(s):raise Invalid()
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if identity(s)!=identity(os.stat(name,dir_fd=root,follow_symlinks=False)):raise Invalid()
        return fd
    except BaseException:
        os.close(fd);raise
def classify(got,expected):
    return (sum(got.get(k)==v for k,v in expected.items()),sum(k not in got for k in expected),sum(k in got and got[k]!=v for k,v in expected.items()))
def examine(root,product=PRODUCT,fixture=FIXTURE,canon_diff=CANON_DIFF):
    expected={**product,**fixture}
    canon={**expected,**canon_diff}
    assert len(expected)<=600 and set(product).isdisjoint(fixture) and set(canon)==set(expected)
    with ExitStack() as stack:
        d=open_dir(root);stack.callback(os.close,d)
        locks=[]
        for name in ('.luna_canal.lock','.luna_automejora.lock'):
            fd=lock_existing(d,name);stack.callback(os.close,fd);locks.append((name,fd))
        # Never open an installation journal. A pending transaction precludes
        # comparison; its contents and paths are not needed.
        names=list_names(d)
        if '.luna_transaccion_actualizacion.json' in names:raise Invalid()
        top=code_names(names)
        if len(top)>600:raise Invalid()
        got={};snap_live={};live_budget=[0]
        # Only known public flat filenames before inspecting the seal.
        for n in sorted(top & set(expected)):
            got[n],snap_live[n]=path_read(d,n,live_budget,expected)
        seal_state='NO_COMPROBADO';live_state='NO_COMPROBADO';vers='NO_COMPROBADA'
        count_py=count_sh=count_other=0
        excluded=0;seal_extra=0;seal_unread=live_unread=0
        seal_map={};manifest_map={};copy_snap={}
        seal_digest=manifest_digest='NO_COMPROBADO'
        sfd=None;mstamp=None;seal_names=None
        if '.luna_last_good' in names:
            try:
                sfd=open_dir('.luna_last_good',d);stack.callback(os.close,sfd)
                seal_names=list_names(sfd)
                vers,manifest_map,mstamp=manifest(sfd)
            except (ValueError,TypeError,RecursionError):
                seal_state='INVALIDO';manifest_map={};sfd=None
            except OSError:
                seal_state='NO_COMPROBADO';manifest_map={};sfd=None
        if manifest_map:
            count_py=sum(k.endswith('.py') for k in manifest_map)
            count_sh=sum(k.endswith('.sh') for k in manifest_map)
            count_other=len(manifest_map)-count_py-count_sh
            eligible={k:v for k,v in manifest_map.items() if private_safe(k,expected)}
            excluded=len(manifest_map)-len(eligible)
            seal_extra=len(seal_names-{'manifest.json'}-{k.split('/')[0] for k in manifest_map})
            copy_budget=[0];bad_copy=False;bad_live=False
            for n,h in sorted(eligible.items()):
                try:
                    v,t=path_read(sfd,n,copy_budget,expected);seal_map[n]=v;copy_snap[n]=t
                    bad_copy|=v!=h
                except FileNotFoundError:bad_copy=True
                except (OSError,ValueError):seal_unread+=1
                try:
                    if n not in got:
                        got[n],snap_live[n]=path_read(d,n,live_budget,expected)
                    bad_live|=got[n]!=h
                except FileNotFoundError:bad_live=True
                except (OSError,ValueError):live_unread+=1
            if list_names(sfd)!=seal_names or identity(os.stat('manifest.json',dir_fd=sfd,follow_symlinks=False))!=mstamp or identity(os.stat('.luna_last_good',dir_fd=d,follow_symlinks=False))!=identity(os.fstat(sfd)):raise Invalid()
            for n,t in copy_snap.items():
                if path_snapshot(sfd,n,expected)!=t:raise Invalid()
            seal_state='DIFIERE' if bad_copy else 'PARCIAL' if excluded or seal_unread or seal_extra else 'IGUAL_MANIF'
            live_state='DIFIERE' if bad_live or top-set(manifest_map) else 'PARCIAL' if excluded or live_unread else 'IGUAL_MANIF'
            # Aggregate hashes exclude contents of paths not approved to read.
            # Report partial rather than misleading digest of a subset.
            if not excluded and not seal_unread and len(seal_map)==len(manifest_map):
                seal_digest=digest(seal_map)
            if not excluded:manifest_digest=digest(manifest_map)
        # Recheck source identity and lock identity before releasing both.
        now=list_names(d)
        if code_names(now)!=top or '.luna_transaccion_actualizacion.json' in now or ('.luna_last_good' in now)!=('.luna_last_good' in names):raise Invalid()
        for n,t in snap_live.items():
            if path_snapshot(d,n,expected)!=t:raise Invalid()
        for name,fd in locks:
            if identity(os.stat(name,dir_fd=d,follow_symlinks=False))!=identity(os.fstat(fd)):raise Invalid()
        final=os.stat(root,follow_symlinks=False);opened=os.fstat(d)
        if not owned_dir(final) or (final.st_dev,final.st_ino)!=(opened.st_dev,opened.st_ino):raise Invalid()
        public={k:v for k,v in got.items() if k in expected}
        missing=set(expected)-set(public)
        changed={k for k in public if public[k]!=expected[k]}
        py={k:v for k,v in got.items() if '/' not in k and k.endswith('.py')}
        py_names={k for k in top if k.endswith('.py')};sh_names=top-py_names
        exact='VARIANTE_PY' if public==expected else 'CANONICA_PY' if public==canon else 'OTRA'
        if exact!='OTRA' and py_names!=set(expected):exact=exact.replace('_PY','_SUBCONJ')
        spublic={k:v for k,v in seal_map.items() if k in expected}
        sexact='VARIANTE_112' if spublic==expected else 'CANONICA_112' if spublic==canon else 'OTRA_O_PARCIAL' if manifest_map else 'NO_COMPROBADA'
        def catalog_label(n,h):
            if h is None:return 'NO_LEIDO'
            return CATALOG[n].get(h,'OTRA_'+h)
        results=[]
        for n in CATALOG:
            results.append(n+' V='+catalog_label(n,got.get(n))+' C='+catalog_label(n,seal_map.get(n)))
        extras=top-set(expected)
        known={}
        for n in sorted(extras):
            label=EXTRA_CATALOG.get(n,{}).get(got.get(n))
            if label:known[n]=label
        shadow={n for n in extras if n.endswith('.py') and n[:-3].lower() in (set(sys.stdlib_module_names)|DEPS)}
        tests={n for n in extras if n.startswith('test_') and n.endswith('.py')}
        collisions=extras&set(TARGET_ADDED)
        exact_coll={n for n in collisions if got.get(n)==TARGET_ADDED[n]}
        changed_other={n for n in changed if n not in CATALOG}
        base_ok=sum(CATALOG[n].get(got.get(n),'').startswith('BASE_') for n in CATALOG)
        # Only known public matched names and known target-names appear.
        # Unknown extra names/hashes remain entirely local.
        pub=','.join(n+':'+known[n] for n in sorted(known)) or '-'
        coll=','.join(n+('=DESTINO' if n in exact_coll else '=OTRO') for n in sorted(collisions)[:12]) or '-'
        if len(collisions)>12:coll+=',+%d'%(len(collisions)-12)
        topmap={k:got[k] for k in top if k in got}
        results += [
            'CONTROL_112='+str(len(public)-len(changed))+'/'+str(len(expected))+' VARIANTES_BASE='+str(base_ok)+'/5 FALTAN='+str(len(missing))+' OTROS_CAMBIOS='+str(len(changed_other))+' SELLO='+seal_state+' VIVO='+live_state,
            'EXTRAS='+str(len(extras))+' PUBLICOS='+str(len(known))+' DESCONOCIDOS='+str(len(extras-set(known)))+' TEST='+str(len(tests))+' SOMBRA='+str(len(shadow))+' NO_LEIDOS='+str(len(extras-set(topmap)))+' COLISIONES='+str(len(collisions))+' MANIF='+str(len(manifest_map))+' EXCLUIDOS='+str(excluded),
            'PUBLICOS_COINCIDENTES='+pub,
            'COLISIONES_DESTINO='+coll,
            'MAPA_VIVO='+ (digest(topmap) if set(topmap)==top else 'PARCIAL')+' BASE_SELLO='+sexact]
        return results
def main():
    if (not sys.flags.isolated or not sys.dont_write_bytecode or not hasattr(os,'getuid') or os.getuid()<10000
        or os.environ.get('HOME')!=str(HOME) or os.environ.get('PREFIX')!=str(PREFIX)):
        print('TERMUX=NO_COMPROBADO');return 2
    try:
        if not Path(sys.executable).resolve().is_relative_to(PREFIX.resolve(strict=True)):raise Invalid()
        home=HOME.resolve(strict=True)
        lines=examine(home/'luna')
    except BlockingIOError:
        print('CONTROL=OCUPADO NO_SE_MODIFICO_NADA');return 1
    except (OSError,ValueError,TypeError,RecursionError,AttributeError):
        print('CONTROL=NO_COMPROBADO NO_SE_MODIFICO_NADA');return 1
    # Read only this checker's own executable's ELF header. It is not a loader, OCR, or production compatibility test.
    try:
        with open('/proc/self/exe','rb') as binary:header=binary.read(20)
        if len(header)!=20 or header[:4]!=bytes((127,69,76,70)) or header[4] not in (1,2) or header[5] not in (1,2):raise Invalid()
        machine=int.from_bytes(header[18:20],'little' if header[5]==1 else 'big')
        elf='ARM64' if machine==183 and header[4]==2 else 'OTRO'
    except (OSError,ValueError):elf='NO_COMPROBADO'
    lines.append('PROCESO_BITS='+str(sys.maxsize.bit_length()+1)+' ELF='+elf)
    print('\n'.join(lines));return 0
if __name__=='__main__':raise SystemExit(main())
