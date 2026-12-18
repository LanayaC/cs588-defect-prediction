# Every buggy file on the six final-test dates

`x` = the file is inside the first 20% of lines for that ordering. none = base model with Equation 1; A, B, C = the LLM methods (quantile rule); per line = base score / lines; changes = changes in the last 12 months; smallest = smallest file first.

Rank = position in the base model's reading order. Test dates = number of final-test dates on which the same file (renames followed) is buggy. Earlier = buggy on at least one oldest or middle date. The same data with more columns: [tables/final_test_positives.csv](tables/final_test_positives.csv).

## cayenne 2016-07-01: 54 buggy files of 1840

| File | Lines | Changes 12m | Past fixes | Rank | Test dates | Earlier | none | A | B | C | per line | changes | smallest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Compiler.java (cayenne-server) | 493 | 2 | 4 | 9 | 1 | yes | x | x | x | x | x |  |  |
| DbLoader.java (cayenne-server) | 522 | 4 | 3 | 10 | 1 | yes | x | x | x | x | x | x |  |
| MergerOptions.java (cayenne-modeler) | 362 | 1 | 6 | 20 | 2 | yes | x | x | x | x | x |  |  |
| EOModelProcessor.java (cayenne-wocompat) | 539 | 3 | 3 | 22 | 1 | yes | x | x | x | x | x | x |  |
| DbImporterTask.java (cayenne-tools) | 259 | 3 | 2 | 23 | 1 | yes | x |  |  | x | x | x |  |
| DbLoaderHelper.java (cayenne-modeler) | 285 | 1 | 4 | 45 | 1 | yes | x | x | x | x | x |  |  |
| CayenneDataObject.java (cayenne-server) | 388 | 4 | 2 | 57 | 2 | yes | x |  | x | x |  | x |  |
| MapLoader.java (cayenne-server) | 936 | 4 | 3 | 83 | 1 | yes | x | x | x | x |  | x |  |
| QueryDescriptorLoader.java (cayenne-server) | 143 | 2 | 0 | 123 | 1 |  | x | x | x | x | x | x |  |
| ObjAttributeValidator.java (cayenne-project) | 137 | 0 | 0 | 145 | 2 |  |  | x |  |  | x |  |  |
| DefaultDataNodeFactory.java (cayenne-server) | 57 | 0 | 0 | 167 | 1 |  |  |  |  |  | x |  | x |
| CreateIfNoSchemaStrategy.java (cayenne-server) | 67 | 2 | 0 | 194 | 1 |  |  |  |  |  | x | x |  |
| BaseSchemaUpdateStrategy.java (cayenne-server) | 28 | 0 | 1 | 203 | 1 | yes |  |  |  |  | x |  | x |
| ObjAttribute.java (cayenne-server) | 213 | 0 | 4 | 213 | 1 | yes |  |  |  |  |  |  |  |
| Procedure.java (cayenne-server) | 140 | 1 | 0 | 214 | 1 |  |  |  |  |  |  |  |  |
| CreateTableToModel.java (cayenne-server) | 43 | 0 | 2 | 227 | 1 |  |  |  |  |  | x |  | x |
| UpgradeHandler_V8.java (cayenne-project) | 139 | 3 | 0 | 242 | 1 |  |  | x |  |  |  | x |  |
| DbImporterMojo.java (maven-cayenne-plugin) | 230 | 4 | 2 | 247 | 1 | yes |  | x | x | x |  | x |  |
| DbImportActionDefault.java (cayenne-tools) | 212 | 2 | 0 | 255 | 1 |  |  |  |  |  |  | x |  |
| DataNode.java (cayenne-server) | 292 | 1 | 1 | 268 | 2 | yes |  | x |  |  |  |  |  |
| EntityMergeSupport.java (cayenne-server) | 275 | 2 | 1 | 304 | 2 |  |  | x |  |  |  | x |  |
| FileProjectSaver.java (cayenne-project) | 224 | 2 | 1 | 307 | 1 | yes |  |  |  |  |  | x |  |
| DbImportConfiguration.java (cayenne-tools) | 227 | 0 | 1 | 315 | 1 | yes |  |  |  |  |  |  |  |
| AbstractToModelToken.java (cayenne-server) | 80 | 0 | 2 | 335 | 2 |  |  |  |  |  | x |  |  |
| DataDomainDBDiffBuilder.java (cayenne-server) | 144 | 1 | 1 | 377 | 1 |  |  |  |  |  |  |  |  |
| NamePatternMatcher.java (cayenne-server) | 121 | 0 | 0 | 393 | 1 |  |  |  |  |  |  |  |  |
| EOModelHelper.java (cayenne-wocompat) | 259 | 1 | 0 | 418 | 1 |  |  |  |  |  |  |  |  |
| SetColumnTypeToModel.java (cayenne-server) | 62 | 0 | 1 | 433 | 1 |  |  |  |  |  | x |  |  |
| CreateObjEntityAction.java (cayenne-modeler) | 91 | 0 | 1 | 456 | 2 |  |  |  |  |  |  |  |  |
| PKDBGeneratorPanel.java (cayenne-modeler) | 115 | 0 | 0 | 487 | 1 |  |  |  |  |  |  |  |  |
| ObjAttributeWrapper.java (cayenne-modeler) | 99 | 0 | 1 | 554 | 1 |  |  |  |  |  |  |  |  |
| DataDomainFlushAction.java (cayenne-server) | 177 | 0 | 1 | 591 | 2 |  |  |  |  |  |  |  |  |
| DbEntitySyncAction.java (cayenne-modeler) | 60 | 0 | 0 | 627 | 2 |  |  |  |  |  |  |  | x |
| ThrowOnPartialOrCreateSchemaStrategy.java (cayenne-server) | 64 | 0 | 0 | 632 | 1 |  |  |  |  |  |  |  |  |
| TransactionResultIteratorDecorator.java (cayenne-server) | 57 | 0 | 0 | 681 | 1 |  |  |  |  |  |  |  | x |
| DataDomainFlattenedBucket.java (cayenne-server) | 65 | 0 | 0 | 741 | 2 |  |  |  |  |  |  |  |  |
| SetPrimaryKeyToModel.java (cayenne-server) | 45 | 0 | 0 | 749 | 1 |  |  |  |  |  |  |  | x |
| ThrowOnPartialSchemaStrategy.java (cayenne-server) | 65 | 1 | 0 | 750 | 1 |  |  |  |  |  |  |  |  |
| MergerTokenSelectorController.java (cayenne-modeler) | 159 | 0 | 2 | 789 | 2 |  |  |  |  |  |  |  |  |
| EntitySyncController.java (cayenne-modeler) | 75 | 0 | 1 | 799 | 1 |  |  |  |  |  |  |  |  |
| AddRelationshipToModel.java (cayenne-server) | 50 | 0 | 1 | 870 | 2 |  |  |  |  |  |  |  | x |
| DbEntityTab.java (cayenne-modeler) | 230 | 0 | 0 | 973 | 2 |  |  |  |  |  |  |  |  |
| PKCustomSequenceGeneratorPanel.java (cayenne-modeler) | 102 | 0 | 0 | 984 | 1 |  |  |  |  |  |  |  |  |
| ServerModule.java (cayenne-server) | 148 | 3 | 0 | 1061 | 3 |  |  |  |  |  |  | x |  |
| AddColumnToModel.java (cayenne-server) | 18 | 0 | 1 | 1076 | 2 |  |  |  |  |  |  |  | x |
| LegacyNameGenerator.java (cayenne-server) | 21 | 0 | 0 | 1185 | 1 |  |  |  |  |  |  |  | x |
| SetNotNullToModel.java (cayenne-server) | 15 | 0 | 1 | 1261 | 1 |  |  |  |  |  |  |  | x |
| PKGeneratorPanel.java (cayenne-modeler) | 36 | 0 | 0 | 1386 | 1 |  |  |  |  |  |  |  | x |
| PKDefaultGeneratorPanel.java (cayenne-modeler) | 13 | 0 | 0 | 1390 | 1 |  |  |  |  |  |  |  | x |
| FieldInjectingDecoratorProvider.java (cayenne-di) | 27 | 0 | 0 | 1403 | 1 |  |  |  |  |  |  |  | x |
| MergerContext.java (cayenne-server) | 12 | 0 | 2 | 1442 | 1 | yes |  |  |  |  |  |  | x |
| ConstructorInjectingDecoratorProvider.java (cayenne-di) | 24 | 0 | 0 | 1447 | 1 |  |  |  |  |  |  |  | x |
| SkipSchemaUpdateStrategy.java (cayenne-server) | 6 | 0 | 0 | 1681 | 1 |  |  |  |  |  |  |  | x |
| SchemaUpdateStrategy.java (cayenne-server) | 6 | 0 | 0 | 1728 | 1 |  |  |  |  |  |  |  | x |
| **Found** | | | | | | | 9 | 12 | 9 | 10 | 14 | 13 | 17 |

## cayenne 2017-01-01: 350 buggy files of 1899

| File | Lines | Changes 12m | Past fixes | Rank | Test dates | Earlier | none | A | B | C | per line | changes | smallest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| PasteAction.java (cayenne-modeler) | 410 | 5 | 4 | 12 | 1 | yes | x | x | x | x | x | x |  |
| ResolveDbRelationshipDialog.java (cayenne-modeler) | 269 | 3 | 2 | 14 | 1 | yes | x | x | x | x | x | x |  |
| DataDomainQueryAction.java (cayenne-server) | 538 | 3 | 9 | 16 | 1 | yes | x | x | x | x | x |  |  |
| DbEntity.java (cayenne-server) | 491 | 4 | 5 | 17 | 1 | yes | x | x | x | x | x | x |  |
| PersistentObjectList.java (cayenne-server) | 295 | 0 | 3 | 20 | 1 | yes | x | x | x | x | x |  |  |
| DbAttributeMerger.java (cayenne-dbsync) | 107 | 6 | 0 | 21 | 1 |  | x |  | x | x | x | x |  |
| Oracle8LOBBatchTranslator.java (cayenne-server) | 104 | 2 | 2 | 23 | 1 | yes | x |  | x | x | x |  |  |
| DataDomainSyncBucket.java (cayenne-server) | 209 | 2 | 2 | 25 | 1 | yes | x | x | x | x | x |  |  |
| Oracle8LOBBatchAction.java (cayenne-server) | 159 | 2 | 1 | 29 | 1 |  | x |  | x | x | x |  |  |
| ClassGenerationAction.java (cayenne-tools) | 353 | 5 | 1 | 30 | 1 | yes | x | x | x | x | x | x |  |
| WinPlatformInitializer.java (cayenne-modeler-win-ext) | 19 | 1 | 0 | 31 | 1 |  | x | x | x | x | x |  | x |
| QueryAssemblerHelper.java (cayenne-server) | 272 | 2 | 3 | 33 | 1 | yes | x |  | x | x | x |  |  |
| DB2Adapter.java (cayenne-server) | 163 | 4 | 4 | 36 | 1 | yes | x | x | x | x | x | x |  |
| FindDialog.java (cayenne-modeler) | 329 | 3 | 1 | 39 | 1 | yes | x | x | x | x | x |  |  |
| Util.java (cayenne-server) | 390 | 4 | 2 | 43 | 1 | yes | x |  | x | x | x | x |  |
| HierarchicalObjectResolver.java (cayenne-server) | 308 | 4 | 6 | 44 | 1 | yes | x |  | x | x | x | x |  |
| EJBQLIdentifierColumnsTranslator.java (cayenne-server) | 165 | 1 | 2 | 45 | 1 | yes | x |  | x | x | x |  |  |
| PrefetchProcessorJointNode.java (cayenne-server) | 183 | 2 | 2 | 46 | 1 | yes | x | x | x | x | x |  |  |
| ProcedureAction.java (cayenne-server) | 116 | 0 | 3 | 49 | 1 | yes | x | x | x | x | x |  |  |
| ProjectUtil.java (cayenne-modeler) | 278 | 2 | 2 | 53 | 1 | yes | x | x | x | x | x |  |  |
| DefaultObjectNameGenerator.java (cayenne-dbsync) | 77 | 9 | 0 | 55 | 1 |  | x |  | x | x | x | x |  |
| ObjectQueryPropertiesPanel.java (cayenne-modeler) | 55 | 2 | 1 | 57 | 1 | yes | x |  | x | x | x |  | x |
| ClientChannel.java (cayenne-client) | 204 | 0 | 2 | 58 | 1 | yes | x | x | x | x | x |  |  |
| SelectQueryMetadata.java (cayenne-server) | 106 | 0 | 3 | 62 | 2 | yes | x | x | x | x | x |  |  |
| DbRelationshipMerger.java (cayenne-dbsync) | 78 | 3 | 0 | 64 | 1 |  | x | x | x | x | x | x |  |
| NamedQuery.java (cayenne-server) | 184 | 5 | 0 | 66 | 1 |  | x | x | x | x | x | x |  |
| DefaultSelectTranslator.java (cayenne-server) | 370 | 2 | 0 | 70 | 2 |  | x | x | x | x |  |  |  |
| ASTGreater.java (cayenne-server) | 40 | 0 | 2 | 71 | 1 | yes | x | x | x | x | x |  | x |
| ASTGreaterOrEqual.java (cayenne-server) | 40 | 0 | 2 | 72 | 1 | yes | x | x | x | x | x |  | x |
| ASTLess.java (cayenne-server) | 40 | 0 | 2 | 73 | 1 | yes | x | x | x | x | x |  | x |
| ASTLessOrEqual.java (cayenne-server) | 40 | 0 | 2 | 74 | 1 | yes | x | x | x | x | x |  | x |
| EntityMergeSupport.java (cayenne-dbsync) | 351 | 18 | 5 | 75 | 2 |  | x | x | x | x |  | x |  |
| JdbcAdapter.java (cayenne-server) | 362 | 4 | 5 | 77 | 1 | yes | x | x |  | x |  | x |  |
| DbEntitySyncAction.java (cayenne-modeler) | 59 | 5 | 1 | 79 | 2 |  | x | x | x | x | x | x |  |
| CreateDbEntityAction.java (cayenne-modeler) | 54 | 3 | 0 | 80 | 1 |  | x |  | x | x | x | x | x |
| DataMap.java (cayenne-server) | 714 | 10 | 3 | 82 | 1 | yes | x |  |  |  |  | x |  |
| DataDomainFlattenedBucket.java (cayenne-server) | 108 | 4 | 2 | 83 | 2 |  | x | x | x | x | x | x |  |
| MySQLAdapter.java (cayenne-server) | 255 | 5 | 4 | 86 | 1 | yes | x | x | x | x | x | x |  |
| ObjEntityTab.java (cayenne-modeler) | 508 | 0 | 3 | 88 | 1 | yes | x | x | x | x |  |  |  |
| ImportEOModelAction.java (cayenne-modeler) | 258 | 5 | 1 | 89 | 1 | yes | x | x | x | x |  | x |  |
| ObjAttributeValidator.java (cayenne-project) | 126 | 1 | 1 | 90 | 2 |  | x | x | x | x | x |  |  |
| ObjAttributeTableModel.java (cayenne-modeler) | 391 | 0 | 2 | 91 | 1 | yes | x | x | x | x |  |  |  |
| SelectById.java (cayenne-server) | 199 | 2 | 1 | 92 | 1 | yes | x | x | x | x | x |  |  |
| EJBQLSelectColumnsTranslator.java (cayenne-server) | 156 | 1 | 4 | 100 | 1 | yes | x | x | x | x | x |  |  |
| PrefetchProcessorTreeBuilder.java (cayenne-server) | 136 | 1 | 6 | 101 | 1 | yes | x |  | x | x | x |  |  |
| ObjectDetachOperation.java (cayenne-server) | 139 | 1 | 1 | 102 | 1 | yes | x |  | x | x | x |  |  |
| PostgresAdapter.java (cayenne-server) | 174 | 5 | 3 | 104 | 2 | yes | x | x | x | x | x | x |  |
| DefaultConfigurationNameMapper.java (cayenne-server) | 73 | 3 | 0 | 109 | 1 |  | x | x | x | x | x | x |  |
| OracleAdapter.java (cayenne-server) | 192 | 4 | 5 | 114 | 1 | yes | x | x | x | x | x | x |  |
| GeneratorController.java (cayenne-modeler) | 434 | 2 | 0 | 115 | 1 |  | x | x | x | x |  |  |  |
| ObjectContextDeleteAction.java (cayenne-server) | 152 | 0 | 1 | 116 | 1 | yes | x | x | x | x | x |  |  |
| DataDomainInsertBucket.java (cayenne-server) | 117 | 0 | 4 | 117 | 1 | yes | x | x | x | x | x |  |  |
| MappingCache.java (cayenne-server) | 198 | 4 | 0 | 118 | 1 |  | x |  | x | x | x | x |  |
| MergerOptions.java (cayenne-modeler) | 282 | 19 | 7 | 121 | 2 | yes | x |  | x | x |  | x |  |
| PersistentObjectMap.java (cayenne-server) | 192 | 0 | 1 | 124 | 1 | yes | x | x | x | x | x |  |  |
| DataDomainLegacyQueryAction.java (cayenne-server) | 128 | 2 | 0 | 125 | 1 |  | x |  | x | x | x |  |  |
| ASTIn.java (cayenne-server) | 79 | 0 | 2 | 126 | 1 | yes | x | x | x |  | x |  |  |
| ObjRelationshipTableModel.java (cayenne-modeler) | 246 | 0 | 0 | 129 | 1 |  | x | x | x | x |  |  |  |
| HSQLDBNoSchemaAdapter.java (cayenne-server) | 44 | 0 | 1 | 131 | 1 | yes | x | x | x |  | x |  | x |
| AshwoodEntitySorter.java (cayenne-server) | 271 | 3 | 0 | 133 | 1 |  | x |  | x | x |  | x |  |
| BaseContext.java (cayenne-server) | 367 | 1 | 3 | 134 | 1 | yes | x |  | x | x |  |  |  |
| ASTEqual.java (cayenne-server) | 92 | 0 | 2 | 135 | 1 | yes | x | x | x | x | x |  |  |
| ObjEntitySyncAction.java (cayenne-modeler) | 55 | 2 | 0 | 138 | 1 |  | x | x | x | x | x |  | x |
| PathChooserComboBoxCellEditor.java (cayenne-modeler) | 203 | 2 | 0 | 140 | 1 |  | x |  | x | x |  |  |  |
| ProjectTreeFactory.java (cayenne-modeler) | 106 | 3 | 0 | 141 | 1 |  | x | x | x | x | x | x |  |
| CayenneDataObject.java (cayenne-server) | 389 | 4 | 4 | 142 | 2 | yes | x | x | x | x |  | x |  |
| DbRelationship.java (cayenne-server) | 320 | 1 | 1 | 145 | 1 |  | x |  | x | x |  |  |  |
| OpenBaseSelectTranslator.java (cayenne-server) | 22 | 0 | 2 | 146 | 1 |  | x | x | x |  | x |  | x |
| CayenneTableModel.java (cayenne-modeler) | 171 | 0 | 1 | 153 | 1 | yes | x | x | x | x | x |  |  |
| EhCacheQueryCache.java (cayenne-server) | 132 | 2 | 1 | 160 | 1 | yes | x |  |  | x | x |  |  |
| DefaultListBuilder.java (cayenne-di) | 100 | 0 | 0 | 161 | 1 |  | x | x |  | x | x |  |  |
| DataNode.java (cayenne-server) | 283 | 2 | 2 | 163 | 2 | yes | x | x |  |  |  |  |  |
| ChangeObjEntityListenerClassAction.java (cayenne-modeler) | 55 | 1 | 0 | 176 | 1 |  |  | x |  |  | x |  | x |
| SortButtonRenderer.java (cayenne-modeler) | 60 | 0 | 0 | 179 | 1 |  |  | x |  |  | x |  |  |
| RowDescriptorBuilder.java (cayenne-server) | 143 | 0 | 2 | 182 | 1 | yes |  | x |  |  | x |  |  |
| ObjEntityAttributeRelationshipTab.java (cayenne-modeler) | 123 | 1 | 0 | 183 | 1 |  |  |  |  |  | x |  |  |
| SQLTemplateAction.java (cayenne-server) | 235 | 6 | 4 | 186 | 1 |  |  | x | x |  |  | x |  |
| DataDomainProvider.java (cayenne-server) | 143 | 2 | 1 | 189 | 1 | yes |  |  |  |  | x |  |  |
| OSQueryCache.java (cayenne-server) | 242 | 0 | 1 | 194 | 1 | yes |  | x |  |  |  |  |  |
| Expression.java (cayenne-server) | 391 | 0 | 3 | 200 | 1 | yes |  | x |  |  |  |  |  |
| SQLiteAdapter.java (cayenne-server) | 89 | 2 | 0 | 201 | 1 |  |  |  |  |  | x |  |  |
| DerbyAdapter.java (cayenne-server) | 130 | 4 | 2 | 209 | 1 | yes |  | x |  |  | x | x |  |
| LikeExpressionHelper.java (cayenne-server) | 90 | 0 | 0 | 210 | 1 |  |  | x |  |  | x |  |  |
| PersistentObjectHolder.java (cayenne-server) | 93 | 0 | 2 | 212 | 1 | yes |  | x |  |  | x |  |  |
| ObjEntity.java (cayenne-server) | 665 | 4 | 3 | 216 | 1 | yes |  | x | x |  |  | x |  |
| NewProjectAction.java (cayenne-modeler) | 44 | 3 | 0 | 217 | 1 |  |  |  |  |  | x | x | x |
| PersistentObjectSet.java (cayenne-server) | 257 | 0 | 1 | 218 | 1 | yes |  | x |  |  |  |  |  |
| RemoveAction.java (cayenne-modeler) | 513 | 4 | 1 | 219 | 1 | yes |  | x |  |  |  | x |  |
| ProcedureTab.java (cayenne-modeler) | 132 | 2 | 0 | 237 | 1 |  |  |  |  |  |  |  |  |
| ChildDiffLoader.java (cayenne-server) | 184 | 0 | 5 | 244 | 1 | yes |  |  |  |  |  |  |  |
| PropertyUtils.java (cayenne-server) | 146 | 0 | 1 | 245 | 1 | yes |  |  |  |  |  |  |  |
| ObjRelationship.java (cayenne-server) | 414 | 1 | 5 | 247 | 1 | yes |  |  |  |  |  |  |  |
| OrderingTranslator.java (cayenne-server) | 58 | 1 | 1 | 256 | 1 |  |  |  |  |  | x |  | x |
| DataContext.java (cayenne-server) | 599 | 4 | 9 | 257 | 2 | yes |  | x |  |  |  | x |  |
| DataDomainFlushAction.java (cayenne-server) | 177 | 3 | 3 | 258 | 2 |  |  |  |  |  |  | x |  |
| RelationshipQuery.java (cayenne-server) | 118 | 0 | 0 | 265 | 1 |  |  |  |  |  |  |  |  |
| ObjectResolver.java (cayenne-server) | 167 | 2 | 5 | 270 | 2 | yes |  |  |  |  |  |  |  |
| JoinStack.java (cayenne-server) | 123 | 0 | 1 | 273 | 2 | yes |  |  |  |  |  |  |  |
| DataDomainUpdateBucket.java (cayenne-server) | 96 | 0 | 1 | 278 | 1 | yes |  |  |  |  |  |  |  |
| CayenneTable.java (cayenne-modeler) | 175 | 0 | 2 | 284 | 1 | yes |  |  |  |  |  |  |  |
| EntityResolver.java (cayenne-server) | 330 | 4 | 6 | 287 | 1 | yes |  | x |  |  |  | x |  |
| FrontBaseAdapter.java (cayenne-server) | 131 | 0 | 1 | 288 | 1 | yes |  |  |  |  |  |  |  |
| SQLTemplateScriptsTab.java (cayenne-modeler) | 245 | 2 | 0 | 295 | 1 |  |  | x |  |  |  |  |  |
| PasteUndoableEdit.java (cayenne-modeler) | 148 | 2 | 2 | 299 | 1 | yes |  | x |  |  |  |  |  |
| CellRenderers.java (cayenne-modeler) | 226 | 5 | 0 | 300 | 1 |  |  | x |  |  |  | x |  |
| OpenBaseAdapter.java (cayenne-server) | 169 | 1 | 1 | 307 | 1 | yes |  |  |  |  |  |  |  |
| ServerModule.java (cayenne-server) | 156 | 5 | 1 | 310 | 3 |  |  |  |  |  |  | x |  |
| ObjectStore.java (cayenne-server) | 587 | 2 | 3 | 311 | 1 |  |  |  |  |  |  |  |  |
| Entity.java (cayenne-server) | 235 | 0 | 1 | 317 | 1 | yes |  |  |  |  |  |  |  |
| SelectQueryMainTab.java (cayenne-modeler) | 259 | 2 | 0 | 325 | 1 |  |  |  |  |  |  |  |  |
| EjbqlQueryScriptsTab.java (cayenne-modeler) | 204 | 3 | 0 | 330 | 1 |  |  |  |  |  |  | x |  |
| DataDomainGraphTab.java (cayenne-modeler) | 118 | 0 | 0 | 337 | 1 |  |  |  |  |  |  |  |  |
| PersistentDescriptorFactory.java (cayenne-server) | 208 | 0 | 1 | 343 | 1 | yes |  |  |  |  |  |  |  |
| DataSourceBuilder.java (cayenne-server) | 62 | 0 | 1 | 344 | 1 | yes |  |  |  |  | x |  |  |
| CreateEmbeddableAction.java (cayenne-modeler) | 68 | 4 | 0 | 349 | 1 |  |  |  |  |  | x | x |  |
| ToolsModule.java (cayenne-tools) | 66 | 2 | 0 | 353 | 1 |  |  |  |  |  | x |  |  |
| ComboBoxCellEditor.java (cayenne-modeler) | 61 | 0 | 2 | 360 | 1 | yes |  |  |  |  | x |  |  |
| ClientServerChannelQueryAction.java (cayenne-server) | 170 | 3 | 3 | 362 | 1 | yes |  |  |  |  |  | x |  |
| DefaultRowReaderFactory.java (cayenne-server) | 140 | 1 | 0 | 363 | 1 |  |  |  |  |  |  |  |  |
| Application.java (cayenne-modeler) | 176 | 1 | 2 | 364 | 1 | yes |  |  |  |  |  |  |  |
| OraclePkGenerator.java (cayenne-server) | 146 | 1 | 2 | 367 | 1 | yes |  |  |  |  |  |  |  |
| Evaluator.java (cayenne-server) | 238 | 0 | 1 | 375 | 1 | yes |  |  |  |  |  |  |  |
| ProjectTreeView.java (cayenne-modeler) | 868 | 3 | 0 | 376 | 1 |  |  |  |  |  |  |  |  |
| SelectQueryPrefetchRouterAction.java (cayenne-server) | 80 | 0 | 2 | 377 | 1 | yes |  |  |  |  |  |  |  |
| OpenProjectAction.java (cayenne-modeler) | 163 | 0 | 0 | 379 | 1 |  |  |  |  |  |  |  |  |
| CreateNodeAction.java (cayenne-modeler) | 59 | 3 | 0 | 383 | 1 |  |  |  |  |  | x | x |  |
| ProjectTreeModel.java (cayenne-modeler) | 144 | 0 | 0 | 387 | 1 |  |  |  |  |  |  |  |  |
| RemoveAttributeAction.java (cayenne-modeler) | 124 | 0 | 0 | 393 | 1 |  |  |  |  |  |  |  |  |
| ObjEntityAttributePanel.java (cayenne-modeler) | 372 | 1 | 0 | 394 | 1 |  |  |  |  |  |  |  |  |
| HSQLDBAdapter.java (cayenne-server) | 152 | 3 | 1 | 395 | 1 | yes |  |  |  |  |  | x |  |
| SelectAction.java (cayenne-server) | 151 | 2 | 3 | 397 | 1 | yes |  |  |  |  |  |  |  |
| DriverDataSource.java (cayenne-server) | 143 | 0 | 0 | 399 | 1 |  |  |  |  |  |  |  |  |
| CalendarType.java (cayenne-server) | 126 | 0 | 0 | 406 | 1 |  |  |  |  |  |  |  |  |
| CayennePreferenceEditor.java (cayenne-modeler) | 120 | 0 | 0 | 407 | 1 |  |  |  |  |  |  |  |  |
| SelectQueryOrderingTab.java (cayenne-modeler) | 285 | 2 | 0 | 408 | 1 |  |  |  |  |  |  |  |  |
| DefaultActionManager.java (cayenne-modeler) | 291 | 2 | 1 | 412 | 1 | yes |  |  |  |  |  |  |  |
| ASTOr.java (cayenne-server) | 61 | 0 | 1 | 418 | 1 |  |  |  |  |  |  |  |  |
| FindDialogView.java (cayenne-modeler) | 155 | 1 | 0 | 423 | 1 |  |  |  |  |  |  |  |  |
| EmbeddableTab.java (cayenne-modeler) | 133 | 0 | 0 | 428 | 1 |  |  |  |  |  |  |  |  |
| CreateRelationshipAction.java (cayenne-modeler) | 87 | 3 | 1 | 441 | 1 |  |  |  |  |  |  | x |  |
| FilterDialog.java (cayenne-modeler) | 144 | 0 | 0 | 444 | 1 |  |  |  |  |  |  |  |  |
| FieldAccessor.java (cayenne-server) | 103 | 0 | 1 | 448 | 1 |  |  |  |  |  |  |  |  |
| EntityRowReader.java (cayenne-server) | 65 | 0 | 0 | 454 | 1 |  |  |  |  |  |  |  |  |
| SelectQueryPrefetchTab.java (cayenne-modeler) | 153 | 2 | 0 | 455 | 1 |  |  |  |  |  |  |  |  |
| SybaseAdapter.java (cayenne-server) | 78 | 5 | 3 | 466 | 1 | yes |  |  | x | x |  | x |  |
| MultiColumnBrowser.java (cayenne-modeler) | 316 | 0 | 0 | 468 | 1 |  |  |  |  |  |  |  |  |
| RemoteIncrementalFaultList.java (cayenne-server) | 364 | 0 | 2 | 470 | 1 |  |  |  |  |  |  |  |  |
| CommonsJdbcEventLogger.java (cayenne-server) | 349 | 1 | 0 | 472 | 1 |  |  |  |  |  |  |  |  |
| TableColumnPreferences.java (cayenne-modeler) | 160 | 0 | 0 | 488 | 1 |  |  |  |  |  |  |  |  |
| DbEntityAttributePanel.java (cayenne-modeler) | 147 | 0 | 0 | 493 | 1 |  |  |  |  |  |  |  |  |
| ExtendedTypeMap.java (cayenne-server) | 133 | 1 | 0 | 496 | 2 |  |  |  |  |  |  |  |  |
| JDBCResultIterator.java (cayenne-server) | 97 | 1 | 1 | 499 | 1 |  |  |  |  |  |  |  |  |
| LifecycleCallbackRegistry.java (cayenne-server) | 270 | 0 | 0 | 506 | 1 |  |  |  |  |  |  |  |  |
| DataNodeSyncQualifierDescriptor.java (cayenne-server) | 114 | 0 | 0 | 508 | 1 |  |  |  |  |  |  |  |  |
| ConfirmRemoveDialog.java (cayenne-modeler) | 54 | 0 | 1 | 510 | 1 | yes |  |  |  |  |  |  | x |
| FindAction.java (cayenne-modeler) | 136 | 3 | 0 | 511 | 1 |  |  |  |  |  |  | x |  |
| MapQueryCache.java (cayenne-server) | 100 | 0 | 1 | 514 | 1 |  |  |  |  |  |  |  |  |
| DbEntityTab.java (cayenne-modeler) | 227 | 4 | 1 | 519 | 2 |  |  |  |  |  |  | x |  |
| CreateProcedureAction.java (cayenne-modeler) | 51 | 4 | 0 | 520 | 1 |  |  |  |  |  |  | x | x |
| CreateAttributeAction.java (cayenne-modeler) | 116 | 3 | 0 | 526 | 1 |  |  |  |  |  |  | x |  |
| OpenBaseJoinStack.java (cayenne-server) | 68 | 0 | 1 | 528 | 1 |  |  |  |  |  |  |  |  |
| Oracle8JoinStack.java (cayenne-server) | 68 | 0 | 1 | 529 | 1 |  |  |  |  |  |  |  |  |
| DefaultWidgetFactory.java (cayenne-modeler) | 60 | 1 | 0 | 532 | 1 |  |  |  |  |  |  |  |  |
| Main.java (cayenne-modeler) | 91 | 4 | 0 | 539 | 1 |  |  |  |  |  |  | x |  |
| ASTObjPath.java (cayenne-server) | 64 | 0 | 1 | 546 | 1 | yes |  |  |  |  |  |  |  |
| TemplateCreator.java (cayenne-modeler) | 128 | 0 | 0 | 549 | 1 |  |  |  |  |  |  |  |  |
| SybasePkGenerator.java (cayenne-server) | 90 | 1 | 2 | 551 | 1 |  |  |  |  |  |  |  |  |
| FirebirdAdapter.java (cayenne-server) | 60 | 1 | 0 | 561 | 1 |  |  |  |  |  |  |  |  |
| ModelerUtil.java (cayenne-modeler) | 151 | 0 | 1 | 567 | 1 | yes |  |  |  |  |  |  |  |
| JoinedIdParentAttachementStrategy.java (cayenne-server) | 51 | 0 | 2 | 569 | 1 |  |  |  |  |  |  |  | x |
| ASTLikeIgnoreCase.java (cayenne-server) | 55 | 0 | 4 | 571 | 1 | yes |  |  |  |  |  |  | x |
| AbstractCallbackMethodsTab.java (cayenne-modeler) | 437 | 0 | 1 | 574 | 1 |  |  |  |  |  |  |  |  |
| SQLServerAdapter.java (cayenne-server) | 52 | 1 | 3 | 575 | 1 | yes |  |  |  |  |  |  | x |
| ByteOrCharArrayFactory.java (cayenne-server) | 137 | 0 | 0 | 577 | 1 |  |  |  |  |  |  |  |  |
| EditorView.java (cayenne-modeler) | 276 | 3 | 1 | 578 | 1 |  |  |  |  |  |  |  |  |
| EntityUtils.java (cayenne-tools) | 134 | 0 | 1 | 584 | 1 | yes |  |  |  |  |  |  |  |
| ASTBetween.java (cayenne-server) | 50 | 0 | 2 | 587 | 1 | yes |  |  |  |  |  |  | x |
| MySQLQualifierTranslator.java (cayenne-server) | 56 | 0 | 0 | 590 | 1 |  |  |  |  |  |  |  | x |
| ProcedureParameterTab.java (cayenne-modeler) | 263 | 0 | 0 | 594 | 1 |  |  |  |  |  |  |  |  |
| CreateProcedureParameterAction.java (cayenne-modeler) | 51 | 3 | 0 | 608 | 1 |  |  |  |  |  |  | x | x |
| EmbeddedAttribute.java (cayenne-server) | 157 | 1 | 0 | 612 | 1 |  |  |  |  |  |  |  |  |
| ASTAnd.java (cayenne-server) | 71 | 0 | 1 | 619 | 1 |  |  |  |  |  |  |  |  |
| BaseGraphBuilder.java (cayenne-modeler) | 389 | 0 | 0 | 620 | 1 |  |  |  |  |  |  |  |  |
| DbJoinTableModel.java (cayenne-modeler) | 116 | 0 | 0 | 630 | 1 |  |  |  |  |  |  |  |  |
| ClientClassGenerationAction.java (cayenne-tools) | 48 | 3 | 0 | 633 | 2 |  |  |  |  |  |  | x | x |
| DefaultMapBuilder.java (cayenne-di) | 65 | 1 | 0 | 634 | 1 |  |  |  |  |  |  |  |  |
| IndirectQuery.java (cayenne-server) | 47 | 1 | 0 | 635 | 1 |  |  |  |  |  |  |  | x |
| MemoryClob.java (cayenne-server) | 137 | 0 | 0 | 637 | 1 |  |  |  |  |  |  |  |  |
| EnumType.java (cayenne-server) | 74 | 1 | 0 | 645 | 1 |  |  |  |  |  |  |  |  |
| OpenBasePkGenerator.java (cayenne-server) | 149 | 1 | 4 | 649 | 1 | yes |  |  |  |  |  |  |  |
| ProjectOpener.java (cayenne-modeler) | 98 | 0 | 0 | 651 | 1 |  |  |  |  |  |  |  |  |
| AddRelationshipToModel.java (cayenne-dbsync) | 57 | 10 | 3 | 654 | 2 |  |  |  |  |  |  | x | x |
| DbEntityAttributeRelationshipTab.java (cayenne-modeler) | 120 | 0 | 0 | 655 | 1 |  |  |  |  |  |  |  |  |
| SaveAction.java (cayenne-modeler) | 54 | 0 | 0 | 657 | 1 |  |  |  |  |  |  |  | x |
| DbEntityRelationshipPanel.java (cayenne-modeler) | 243 | 0 | 0 | 659 | 1 |  |  |  |  |  |  |  |  |
| ASTNotLikeIgnoreCase.java (cayenne-server) | 52 | 0 | 2 | 661 | 1 | yes |  |  |  |  |  |  | x |
| ConditionNode.java (cayenne-server) | 15 | 0 | 0 | 664 | 1 |  |  |  |  |  | x |  | x |
| CustomTypeComboBoxEditor.java (cayenne-modeler) | 67 | 0 | 0 | 668 | 1 |  |  |  |  |  |  |  |  |
| SimpleNode.java (cayenne-server) | 314 | 0 | 7 | 673 | 1 | yes |  |  |  |  |  |  |  |
| ObjEntityRelationshipPanel.java (cayenne-modeler) | 353 | 1 | 0 | 674 | 1 |  |  |  |  |  |  |  |  |
| AbstractQuery.java (cayenne-server) | 67 | 1 | 0 | 679 | 1 |  |  |  |  |  |  |  |  |
| ObjectIdQuery.java (cayenne-server) | 103 | 0 | 0 | 682 | 1 |  |  |  |  |  |  |  |  |
| ASTDbPath.java (cayenne-server) | 123 | 0 | 0 | 684 | 1 |  |  |  |  |  |  |  |  |
| MergerTokenSelectorController.java (cayenne-modeler) | 159 | 8 | 3 | 689 | 2 |  |  |  |  |  |  | x |  |
| RawQueryPropertiesPanel.java (cayenne-modeler) | 99 | 3 | 0 | 693 | 1 |  |  |  |  |  |  | x |  |
| IndexPropertyList.java (cayenne-server) | 197 | 0 | 0 | 694 | 1 |  |  |  |  |  |  |  |  |
| Oracle8Adapter.java (cayenne-server) | 67 | 0 | 2 | 696 | 1 | yes |  |  |  |  |  |  |  |
| EJBQLQuery.java (cayenne-server) | 168 | 2 | 0 | 697 | 1 |  |  |  | x |  |  |  |  |
| UnsavedChangesDialog.java (cayenne-modeler) | 68 | 0 | 1 | 707 | 1 | yes |  |  |  |  |  |  |  |
| DataDomain.java (cayenne-server) | 397 | 0 | 1 | 708 | 1 |  |  |  |  |  |  |  |  |
| ASTLike.java (cayenne-server) | 51 | 0 | 2 | 722 | 1 |  |  |  |  |  |  |  | x |
| DbRelationshipTableModel.java (cayenne-modeler) | 179 | 0 | 0 | 723 | 1 |  |  |  |  |  |  |  |  |
| TemplatePreferences.java (cayenne-modeler) | 106 | 0 | 0 | 732 | 1 |  |  |  |  |  |  |  |  |
| FilterController.java (cayenne-modeler) | 58 | 0 | 0 | 738 | 1 |  |  |  |  |  |  |  | x |
| ASTNotIn.java (cayenne-server) | 66 | 0 | 1 | 741 | 1 |  |  |  |  |  |  |  |  |
| EmbeddableAttributeTab.java (cayenne-modeler) | 196 | 0 | 0 | 745 | 1 |  |  |  |  |  |  |  |  |
| EntityDisplayEventType.java (cayenne-modeler) | 55 | 0 | 0 | 747 | 1 |  |  |  |  |  |  |  | x |
| ASTNotBetween.java (cayenne-server) | 49 | 0 | 2 | 755 | 1 | yes |  |  |  |  |  |  | x |
| DeepMergeOperation.java (cayenne-server) | 100 | 0 | 1 | 759 | 1 | yes |  |  |  |  |  |  |  |
| FlattenedArcKey.java (cayenne-server) | 221 | 1 | 7 | 761 | 1 | yes |  |  |  |  |  |  |  |
| XMPPBridge.java (cayenne-server) | 183 | 0 | 0 | 762 | 1 |  |  |  |  |  |  |  |  |
| CayenneAction.java (cayenne-modeler) | 128 | 0 | 0 | 768 | 1 |  |  |  |  |  |  |  |  |
| IdRowReader.java (cayenne-server) | 68 | 0 | 0 | 770 | 1 |  |  |  |  |  |  |  |  |
| RemoveCallbackMethodAction.java (cayenne-modeler) | 59 | 0 | 0 | 773 | 1 |  |  |  |  |  |  |  |  |
| LogConsole.java (cayenne-modeler) | 192 | 0 | 0 | 774 | 1 |  |  |  |  |  |  |  |  |
| SQLExec.java (cayenne-server) | 118 | 3 | 0 | 778 | 2 |  |  |  |  |  |  | x |  |
| DistinctResultIterator.java (cayenne-server) | 102 | 1 | 0 | 779 | 1 |  |  |  |  |  |  |  |  |
| AttributeDisplayEventType.java (cayenne-modeler) | 71 | 0 | 0 | 785 | 1 |  |  |  |  |  |  |  |  |
| RelationshipDisplayEventType.java (cayenne-modeler) | 71 | 0 | 0 | 786 | 1 |  |  |  |  |  |  |  |  |
| DB2QualifierTranslator.java (cayenne-server) | 70 | 0 | 0 | 787 | 1 |  |  |  |  |  |  |  |  |
| IncrementalFaultList.java (cayenne-server) | 482 | 1 | 2 | 788 | 1 |  |  |  |  |  |  |  |  |
| ObjAttributeInfoDialogView.java (cayenne-modeler) | 176 | 1 | 0 | 790 | 1 |  |  |  |  |  |  |  |  |
| SerializableTypeFactory.java (cayenne-server) | 66 | 0 | 0 | 798 | 1 |  |  |  |  |  |  |  |  |
| AutoCompletion.java (cayenne-modeler) | 189 | 0 | 0 | 802 | 1 |  |  |  |  |  |  |  |  |
| JTextFieldUndoListener.java (cayenne-modeler) | 71 | 0 | 0 | 808 | 1 |  |  |  |  |  |  |  |  |
| UUIDType.java (cayenne-server) | 57 | 0 | 0 | 810 | 2 |  |  |  |  |  |  |  | x |
| ConnectionAwareResultIterator.java (cayenne-server) | 67 | 0 | 0 | 814 | 1 |  |  |  |  |  |  |  |  |
| TableHeaderListener.java (cayenne-modeler) | 94 | 0 | 0 | 827 | 1 |  |  |  |  |  |  |  |  |
| OSXWidgetFactory.java (cayenne-modeler-mac-ext) | 64 | 0 | 0 | 828 | 1 |  |  |  |  |  |  |  |  |
| DataDomainIndirectDiffBuilder.java (cayenne-server) | 95 | 0 | 0 | 829 | 1 |  |  |  |  |  |  |  |  |
| ASTNotEqual.java (cayenne-server) | 45 | 0 | 2 | 837 | 1 | yes |  |  |  |  |  |  | x |
| CayenneModelerFrame.java (cayenne-modeler) | 354 | 2 | 1 | 840 | 1 |  |  |  |  |  |  |  |  |
| BevelArrowIcon.java (cayenne-modeler) | 134 | 0 | 0 | 841 | 1 |  |  |  |  |  |  |  |  |
| ChildrenMapPreference.java (cayenne-modeler) | 100 | 0 | 0 | 843 | 1 |  |  |  |  |  |  |  |  |
| ProcedureParameterTableModel.java (cayenne-modeler) | 215 | 0 | 0 | 870 | 1 |  |  |  |  |  |  |  |  |
| DefaultBatchTranslatorFactory.java (cayenne-server) | 30 | 0 | 0 | 871 | 1 |  |  |  |  |  |  |  | x |
| DIUtil.java (cayenne-di) | 15 | 0 | 0 | 874 | 1 |  |  |  |  |  | x |  | x |
| Java8Module.java (cayenne-java8) | 16 | 1 | 0 | 877 | 1 |  |  |  |  |  | x |  | x |
| ASTNot.java (cayenne-server) | 50 | 0 | 2 | 883 | 1 | yes |  |  |  |  |  |  | x |
| DispatchHelper.java (cayenne-server) | 25 | 0 | 0 | 890 | 1 |  |  |  |  |  |  |  | x |
| Cayenne.java (cayenne-server) | 218 | 1 | 0 | 891 | 1 |  |  |  |  |  |  |  |  |
| JdbcPkGenerator.java (cayenne-server) | 235 | 2 | 7 | 895 | 1 | yes |  |  |  |  |  |  |  |
| JCayenneTextPane.java (cayenne-modeler) | 281 | 0 | 0 | 902 | 1 |  |  |  |  |  |  |  |  |
| CreateDataMapAction.java (cayenne-modeler) | 42 | 3 | 0 | 906 | 1 |  |  |  |  |  |  | x | x |
| UtilDateType.java (cayenne-server) | 80 | 0 | 0 | 908 | 1 |  |  |  |  |  |  |  |  |
| ToOneFault.java (cayenne-server) | 58 | 0 | 0 | 911 | 1 |  |  |  |  |  |  |  | x |
| PrefetchSelectQuery.java (cayenne-server) | 54 | 0 | 1 | 912 | 1 | yes |  |  |  |  |  |  | x |
| DataDomainView.java (cayenne-modeler) | 211 | 0 | 1 | 915 | 1 |  |  |  |  |  |  |  |  |
| ExtendedEnumType.java (cayenne-server) | 102 | 1 | 0 | 923 | 1 |  |  |  |  |  |  |  |  |
| EntityDisplayAction.java (cayenne-modeler) | 66 | 0 | 0 | 928 | 1 |  |  |  |  |  |  |  |  |
| ClassDescriptorMap.java (cayenne-server) | 69 | 0 | 1 | 929 | 1 |  |  |  |  |  |  |  |  |
| CreateCallbackMethodAction.java (cayenne-modeler) | 56 | 4 | 0 | 930 | 1 |  |  |  |  |  |  | x | x |
| ASTNotLike.java (cayenne-server) | 47 | 0 | 1 | 932 | 1 |  |  |  |  |  |  |  | x |
| CayenneContext.java (cayenne-server) | 228 | 1 | 7 | 944 | 1 | yes |  |  |  |  |  |  |  |
| PoolingDataSourceBuilder.java (cayenne-server) | 51 | 0 | 0 | 946 | 1 |  |  |  |  |  |  |  | x |
| GenerateCodeAction.java (cayenne-modeler) | 45 | 1 | 0 | 953 | 1 |  |  |  |  |  |  |  | x |
| ByteType.java (cayenne-server) | 45 | 0 | 0 | 956 | 1 |  |  |  |  |  |  |  | x |
| ShortType.java (cayenne-server) | 45 | 0 | 0 | 957 | 1 |  |  |  |  |  |  |  | x |
| EnumTypeFactory.java (cayenne-server) | 13 | 0 | 0 | 961 | 1 |  |  |  |  |  | x |  | x |
| VelocitySQLTemplateProcessor.java (cayenne-server) | 134 | 1 | 0 | 967 | 1 |  |  |  |  |  |  |  |  |
| DbEntityCounterpartAction.java (cayenne-modeler) | 78 | 0 | 0 | 968 | 1 |  |  |  |  |  |  |  |  |
| DataDomainDeleteBucket.java (cayenne-server) | 76 | 0 | 0 | 973 | 1 |  |  |  |  |  |  |  |  |
| BigIntegerType.java (cayenne-server) | 48 | 0 | 0 | 987 | 1 |  |  |  |  |  |  |  | x |
| CayenneProjectPreferences.java (cayenne-modeler) | 50 | 0 | 0 | 990 | 1 |  |  |  |  |  |  |  | x |
| ClasspathPreferencesView.java (cayenne-modeler) | 43 | 0 | 0 | 1047 | 1 |  |  |  |  |  |  |  | x |
| AbstractToModelToken.java (cayenne-dbsync) | 70 | 7 | 3 | 1051 | 2 |  |  |  |  |  |  | x |  |
| OSXPlatformInitializer.java (cayenne-modeler-mac-ext) | 76 | 0 | 0 | 1052 | 1 |  |  |  |  |  |  |  |  |
| ObjEntityCounterpartAction.java (cayenne-modeler) | 47 | 0 | 0 | 1064 | 1 |  |  |  |  |  |  |  | x |
| EditorTextField.java (cayenne-modeler) | 49 | 0 | 0 | 1075 | 1 |  |  |  |  |  |  |  | x |
| DataMapView.java (cayenne-modeler) | 476 | 0 | 0 | 1088 | 1 |  |  |  |  |  |  |  |  |
| H2Adapter.java (cayenne-server) | 32 | 1 | 0 | 1089 | 1 |  |  |  |  |  |  |  | x |
| WelcomeScreen.java (cayenne-modeler) | 111 | 3 | 0 | 1090 | 1 |  |  |  |  |  |  | x |  |
| CopyAction.java (cayenne-modeler) | 85 | 0 | 0 | 1093 | 1 |  |  |  |  |  |  |  |  |
| BeanActionBinding.java (cayenne-modeler) | 52 | 0 | 0 | 1098 | 1 |  |  |  |  |  |  |  | x |
| TransactionFilter.java (cayenne-server) | 49 | 0 | 0 | 1102 | 1 |  |  |  |  |  |  |  | x |
| RemoveEntityListenerForDataMapAction.java (cayenne-modeler) | 42 | 0 | 0 | 1104 | 1 |  |  |  |  |  |  |  | x |
| SuggestionList.java (cayenne-modeler) | 87 | 0 | 0 | 1111 | 1 |  |  |  |  |  |  |  |  |
| Relationship.java (cayenne-server) | 80 | 0 | 0 | 1112 | 1 |  |  |  |  |  |  |  |  |
| DisplayEventType.java (cayenne-modeler) | 46 | 0 | 0 | 1114 | 1 |  |  |  |  |  |  |  | x |
| DefaultObjectMapRetainStrategy.java (cayenne-server) | 34 | 0 | 0 | 1116 | 1 |  |  |  |  |  |  |  | x |
| WidgetFactory.java (cayenne-modeler) | 16 | 1 | 0 | 1121 | 1 |  |  |  |  |  |  |  | x |
| GenericPlatformInitializer.java (cayenne-modeler-generic-ext) | 37 | 1 | 0 | 1122 | 1 |  |  |  |  |  |  |  | x |
| FrontBasePkGenerator.java (cayenne-server) | 88 | 1 | 1 | 1132 | 1 |  |  |  |  |  |  |  |  |
| HSQLQualifierTranslator.java (cayenne-server) | 25 | 1 | 0 | 1136 | 1 |  |  |  |  |  |  |  | x |
| CallbackDescriptorTableModel.java (cayenne-modeler) | 76 | 0 | 0 | 1139 | 1 |  |  |  |  |  |  |  |  |
| SubclassTypeFactory.java (cayenne-server) | 25 | 0 | 0 | 1140 | 1 |  |  |  |  |  |  |  | x |
| DataDomainFlushObserver.java (cayenne-server) | 88 | 0 | 0 | 1145 | 1 |  |  |  |  |  |  |  |  |
| LinkDataMapsAction.java (cayenne-modeler) | 42 | 1 | 0 | 1155 | 1 |  |  |  |  |  |  |  | x |
| OSXCayenneModelerModule.java (cayenne-modeler-mac-ext) | 11 | 0 | 0 | 1171 | 1 |  |  |  |  |  |  |  | x |
| CreateQueryAction.java (cayenne-modeler) | 38 | 2 | 0 | 1176 | 1 |  |  |  |  |  |  |  | x |
| MappedSelect.java (cayenne-server) | 179 | 1 | 0 | 1182 | 1 |  |  |  |  |  |  |  |  |
| CreateObjEntityAction.java (cayenne-modeler) | 97 | 12 | 4 | 1183 | 2 |  |  |  |  |  |  | x |  |
| MigrateAction.java (cayenne-modeler) | 43 | 13 | 0 | 1215 | 1 |  |  |  |  |  |  | x | x |
| DerbyQualifierTranslator.java (cayenne-server) | 31 | 0 | 0 | 1217 | 1 |  |  |  |  |  |  |  | x |
| ObjectType.java (cayenne-server) | 33 | 0 | 0 | 1219 | 1 |  |  |  |  |  |  |  | x |
| BigDecimalType.java (cayenne-server) | 34 | 0 | 0 | 1223 | 1 |  |  |  |  |  |  |  | x |
| DateType.java (cayenne-server) | 34 | 0 | 0 | 1224 | 1 |  |  |  |  |  |  |  | x |
| TimeType.java (cayenne-server) | 34 | 0 | 0 | 1225 | 1 |  |  |  |  |  |  |  | x |
| TimestampType.java (cayenne-server) | 34 | 0 | 0 | 1226 | 1 |  |  |  |  |  |  |  | x |
| OracleEJBQLConditionTranslator.java (cayenne-server) | 34 | 0 | 0 | 1227 | 1 |  |  |  |  |  |  |  | x |
| DoubleType.java (cayenne-server) | 35 | 0 | 0 | 1310 | 1 |  |  |  |  |  |  |  | x |
| FloatType.java (cayenne-server) | 35 | 0 | 0 | 1311 | 1 |  |  |  |  |  |  |  | x |
| IntegerType.java (cayenne-server) | 35 | 0 | 0 | 1312 | 1 |  |  |  |  |  |  |  | x |
| LongType.java (cayenne-server) | 35 | 0 | 0 | 1313 | 1 |  |  |  |  |  |  |  | x |
| IteratedSelectObserver.java (cayenne-server) | 38 | 0 | 0 | 1317 | 1 |  |  |  |  |  |  |  | x |
| ImageRendererColumn.java (cayenne-modeler) | 32 | 0 | 0 | 1331 | 1 |  |  |  |  |  |  |  | x |
| ClientChannelProvider.java (cayenne-client) | 24 | 1 | 0 | 1344 | 1 |  |  |  |  |  |  |  | x |
| Oracle8SelectTranslator.java (cayenne-server) | 14 | 0 | 2 | 1364 | 1 |  |  |  |  |  |  |  | x |
| RemoveEntityListenerAction.java (cayenne-modeler) | 42 | 0 | 0 | 1373 | 1 |  |  |  |  |  |  |  | x |
| JEditTextAreaUndoable.java (cayenne-modeler) | 75 | 0 | 0 | 1375 | 1 |  |  |  |  |  |  |  |  |
| DbAttributePathComboBoxRenderer.java (cayenne-modeler) | 23 | 0 | 0 | 1399 | 1 |  |  |  |  |  |  |  | x |
| NavigateBackwardAction.java (cayenne-modeler) | 22 | 0 | 0 | 1417 | 1 |  |  |  |  |  |  |  | x |
| NavigateForwardAction.java (cayenne-modeler) | 22 | 0 | 0 | 1418 | 1 |  |  |  |  |  |  |  | x |
| MapBuilder.java (cayenne-di) | 10 | 0 | 0 | 1427 | 1 |  |  |  |  |  |  |  | x |
| BatchQueryRow.java (cayenne-server) | 39 | 0 | 0 | 1447 | 1 |  |  |  |  |  |  |  | x |
| LocalDateTimeType.java (cayenne-java8) | 27 | 0 | 0 | 1456 | 1 |  |  |  |  |  |  |  | x |
| LocalDateType.java (cayenne-java8) | 27 | 0 | 0 | 1457 | 1 |  |  |  |  |  |  |  | x |
| LocalTimeType.java (cayenne-java8) | 27 | 0 | 0 | 1458 | 1 |  |  |  |  |  |  |  | x |
| FilterAction.java (cayenne-modeler) | 27 | 0 | 0 | 1459 | 1 |  |  |  |  |  |  |  | x |
| AboutAction.java (cayenne-modeler) | 19 | 0 | 0 | 1486 | 1 |  |  |  |  |  |  |  | x |
| BooleanType.java (cayenne-server) | 40 | 0 | 0 | 1503 | 1 |  |  |  |  |  |  |  | x |
| LogConsoleView.java (cayenne-modeler) | 61 | 0 | 0 | 1504 | 1 |  |  |  |  |  |  |  |  |
| AddColumnToModel.java (cayenne-dbsync) | 25 | 8 | 3 | 1511 | 2 |  |  |  | x | x |  | x | x |
| PreferenceDialogView.java (cayenne-modeler) | 68 | 0 | 0 | 1526 | 1 |  |  |  |  |  |  |  |  |
| CutAction.java (cayenne-modeler) | 41 | 0 | 0 | 1546 | 1 |  |  |  |  |  |  |  | x |
| ListenerClassSelectionEvent.java (cayenne-modeler) | 12 | 0 | 0 | 1578 | 1 |  |  |  |  |  |  |  | x |
| BoardTableCellRenderer.java (cayenne-modeler) | 12 | 0 | 0 | 1580 | 1 |  |  |  |  |  |  |  | x |
| ExtendedType.java (cayenne-server) | 15 | 0 | 0 | 1592 | 1 |  |  |  |  |  |  |  | x |
| AttributeDisplayEvent.java (cayenne-modeler) | 29 | 0 | 0 | 1615 | 1 |  |  |  |  |  |  |  | x |
| TemplatePreferencesView.java (cayenne-modeler) | 37 | 0 | 0 | 1642 | 1 |  |  |  |  |  |  |  | x |
| JUndoableCayenneTextPane.java (cayenne-modeler) | 23 | 0 | 0 | 1668 | 1 |  |  |  |  |  |  |  | x |
| UndoAction.java (cayenne-modeler) | 31 | 0 | 0 | 1681 | 1 |  |  |  |  |  |  |  | x |
| IngresAdapter.java (cayenne-server) | 100 | 4 | 7 | 1682 | 1 | yes |  |  |  |  |  | x |  |
| RedoAction.java (cayenne-modeler) | 36 | 0 | 0 | 1687 | 1 |  |  |  |  |  |  |  | x |
| ASTTrue.java (cayenne-server) | 37 | 0 | 0 | 1707 | 1 |  |  |  |  |  |  |  | x |
| ASTFalse.java (cayenne-server) | 38 | 0 | 0 | 1708 | 1 |  |  |  |  |  |  |  | x |
| HierarchicalObjectResolverNode.java (cayenne-server) | 36 | 1 | 7 | 1717 | 1 | yes |  |  |  |  |  |  | x |
| SelectTranslator.java (cayenne-server) | 13 | 1 | 8 | 1737 | 1 | yes |  |  |  |  |  |  | x |
| ModelerConstants.java (cayenne-modeler) | 5 | 0 | 0 | 1762 | 1 |  |  |  |  |  |  |  | x |
| ListenerClassSelectionListener.java (cayenne-modeler) | 5 | 0 | 0 | 1772 | 1 |  |  |  |  |  |  |  | x |
| **Found** | | | | | | | 72 | 68 | 72 | 69 | 76 | 63 | 110 |

## cayenne 2017-07-01: 18 buggy files of 1999

| File | Lines | Changes 12m | Past fixes | Rank | Test dates | Earlier | none | A | B | C | per line | changes | smallest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ExpressionFactory.java (cayenne-server) | 645 | 7 | 0 | 28 | 1 |  | x | x | x | x | x | x |  |
| DataContext.java (cayenne-server) | 616 | 7 | 11 | 32 | 2 | yes | x | x | x | x | x | x |  |
| DefaultSelectTranslator.java (cayenne-server) | 575 | 12 | 2 | 39 | 2 |  | x | x | x | x | x | x |  |
| ClientClassGenerationAction.java (cayenne-cgen) | 54 | 2 | 1 | 45 | 2 |  | x | x | x | x | x |  | x |
| SelectQueryMetadata.java (cayenne-server) | 328 | 9 | 6 | 68 | 2 | yes | x | x | x | x | x | x |  |
| DataContextQueryAction.java (cayenne-server) | 141 | 1 | 2 | 131 | 1 | yes | x |  | x | x | x |  |  |
| EJBQLAggregateColumnTranslator.java (cayenne-server) | 106 | 0 | 3 | 169 | 1 | yes |  | x |  |  | x |  |  |
| ExtendedTypeMap.java (cayenne-server) | 133 | 1 | 1 | 170 | 2 |  |  |  |  |  | x |  |  |
| ImportUtils.java (cayenne-cgen) | 143 | 2 | 1 | 171 | 1 |  |  |  |  |  | x |  |  |
| SQLExec.java (cayenne-server) | 118 | 2 | 1 | 285 | 2 |  |  |  |  |  |  |  |  |
| JoinStack.java (cayenne-server) | 123 | 1 | 2 | 299 | 2 | yes |  |  |  |  |  |  |  |
| PostgresAdapter.java (cayenne-server) | 176 | 5 | 5 | 411 | 2 | yes |  |  |  |  |  | x |  |
| ObjectContextQueryAction.java (cayenne-server) | 225 | 2 | 5 | 413 | 1 | yes |  |  |  |  |  |  |  |
| ValueObjectTypeFactory.java (cayenne-server) | 60 | 3 | 1 | 477 | 2 |  |  |  |  |  |  |  |  |
| ServerModule.java (cayenne-server) | 208 | 13 | 2 | 518 | 3 |  |  |  |  |  |  | x |  |
| LifecycleCallbackEventHandler.java (cayenne-server) | 102 | 1 | 1 | 826 | 1 |  |  |  |  |  |  |  |  |
| ObjectResolver.java (cayenne-server) | 166 | 5 | 7 | 1283 | 2 | yes |  |  |  |  |  | x |  |
| EJBQLOrderByTranslator.java (cayenne-server) | 40 | 0 | 0 | 1575 | 1 |  |  |  |  |  |  |  | x |
| **Found** | | | | | | | 6 | 6 | 6 | 6 | 9 | 7 | 2 |

## manifoldcf 2017-07-01: 18 buggy files of 1041

| File | Lines | Changes 12m | Past fixes | Rank | Test dates | Earlier | none | A | B | C | per line | changes | smallest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HttpPoster.java (solr) | 1288 | 5 | 26 | 2 | 3 | yes | x | x | x | x | x | x |  |
| Configuration.java (core) | 700 | 3 | 0 | 13 | 2 |  | x |  |  | x | x | x |  |
| TikaExtractor.java (tikaservice) | 772 | 10 | 0 | 15 | 1 |  | x | x | x | x | x | x |  |
| ThrottledFetcher.java (rss) | 949 | 1 | 5 | 18 | 1 | yes | x |  |  | x | x |  |  |
| SharedDriveConnector.java (jcifs) | 4013 | 2 | 9 | 39 | 1 | yes |  |  |  |  |  | x |  |
| SharePointAuthority.java (sharepoint) | 764 | 0 | 14 | 45 | 1 | yes |  |  |  |  | x |  |  |
| ConfluenceClient.java (confluence) | 453 | 4 | 2 | 51 | 2 | yes |  |  |  |  | x | x |  |
| ScriptParser.java (script-engine) | 1153 | 1 | 1 | 56 | 1 | yes |  |  |  |  |  |  |  |
| LivelinkConnector.java (livelink) | 5121 | 1 | 8 | 103 | 1 | yes |  |  |  |  |  |  |  |
| SharePointRepository.java (sharepoint) | 3517 | 0 | 31 | 110 | 1 | yes |  |  |  |  |  |  |  |
| ConfluenceRepositoryConnector.java (confluence) | 766 | 1 | 0 | 114 | 2 |  |  |  |  |  |  |  |  |
| JiraSession.java (jira) | 273 | 0 | 3 | 213 | 2 | yes |  |  |  |  |  |  |  |
| FileOutputConnector.java (filesystem) | 582 | 2 | 3 | 271 | 1 | yes |  |  |  |  |  | x |  |
| JiraSession.java (jira) | 241 | 0 | 3 | 322 | 1 | yes |  |  |  |  |  |  |  |
| ThrottledFetcher.java (webcrawler) | 1630 | 0 | 10 | 347 | 1 | yes |  |  |  |  |  |  |  |
| ElasticSearchConnection.java (elasticsearch) | 312 | 0 | 2 | 352 | 1 | yes |  |  |  |  |  |  |  |
| AlfrescoAuthorityConnector.java (alfresco-webscript) | 114 | 0 | 0 | 355 | 1 |  |  |  |  |  |  |  | x |
| MeridioWrapper.java (meridio) | 1702 | 0 | 2 | 400 | 1 | yes |  |  |  |  |  |  |  |
| **Found** | | | | | | | 4 | 2 | 2 | 4 | 6 | 6 | 1 |

## manifoldcf 2018-01-01: 7 buggy files of 1047

| File | Lines | Changes 12m | Past fixes | Rank | Test dates | Earlier | none | A | B | C | per line | changes | smallest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HttpPoster.java (solr) | 1288 | 5 | 27 | 2 | 3 | yes | x | x | x | x | x | x |  |
| DCTM.java (documentum) | 3756 | 3 | 4 | 8 | 2 | yes | x | x | x | x |  | x |  |
| SolrConnector.java (solr) | 1988 | 1 | 6 | 72 | 1 | yes |  |  |  |  |  |  |  |
| JiraSession.java (jira) | 273 | 1 | 4 | 73 | 2 | yes |  |  |  |  | x | x |  |
| ElasticSearchIndex.java (elasticsearch) | 347 | 1 | 7 | 75 | 2 | yes |  |  |  |  | x | x |  |
| DocumentumImpl.java (documentum) | 355 | 1 | 1 | 172 | 1 | yes |  |  |  |  |  | x |  |
| JobQueue.java (pull-agent) | 1400 | 0 | 16 | 229 | 1 | yes |  |  |  |  |  |  |  |
| **Found** | | | | | | | 2 | 2 | 2 | 2 | 3 | 5 | 0 |

## manifoldcf 2018-07-01: 13 buggy files of 1058

| File | Lines | Changes 12m | Past fixes | Rank | Test dates | Earlier | none | A | B | C | per line | changes | smallest |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HttpPoster.java (solr) | 1327 | 6 | 29 | 1 | 3 | yes | x | x | x | x | x | x |  |
| ModifiedHttpSolrClient.java (solr) | 246 | 1 | 9 | 2 | 1 | yes | x |  |  |  | x | x |  |
| DCTM.java (documentum) | 3760 | 4 | 5 | 7 | 2 | yes | x |  |  | x |  | x |  |
| Configuration.java (core) | 703 | 2 | 1 | 10 | 2 |  | x | x | x | x | x | x |  |
| JobManager.java (pull-agent) | 7504 | 0 | 38 | 42 | 1 | yes |  |  |  |  |  |  |  |
| ConfluenceClient.java (confluence) | 453 | 1 | 3 | 48 | 2 | yes |  |  |  |  | x | x |  |
| ElasticSearchIndex.java (elasticsearch) | 347 | 1 | 8 | 63 | 2 | yes |  |  |  |  | x | x |  |
| ConfluenceRepositoryConnector.java (confluence) | 766 | 2 | 2 | 65 | 2 |  |  |  |  |  |  | x |  |
| HopDeleteDeps.java (pull-agent) | 151 | 0 | 0 | 170 | 1 |  |  |  |  |  | x |  | x |
| GoogleDriveRepositoryConnector.java (googledrive) | 927 | 0 | 3 | 206 | 1 | yes |  |  |  |  |  |  |  |
| CmisOutputConnector.java (cmis) | 738 | 1 | 0 | 225 | 1 |  |  |  |  |  |  | x |  |
| HopCount.java (pull-agent) | 2005 | 0 | 7 | 246 | 1 | yes |  |  |  |  |  |  |  |
| ConfluenceConfiguration.java (confluence) | 24 | 0 | 0 | 467 | 1 |  |  |  |  |  | x |  | x |
| **Found** | | | | | | | 4 | 2 | 2 | 3 | 7 | 8 | 2 |
