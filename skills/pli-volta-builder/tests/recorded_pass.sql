-- A stretch of a real recording: nsys 2024.6.2, `volta_probe memory` on a V100-SXM2-32GB, 29 December 2026: one copy of 1 GB, the read that proves it, and what belongs to them.
-- Written by `nsys export -t sqlite`; four of its tables, all their columns, nothing changed but the process numbers (0 here). Test material of test_whole_pass.py.
CREATE TABLE CUPTI_ACTIVITY_KIND_KERNEL ( start INTEGER NOT NULL, end INTEGER NOT NULL, deviceId INTEGER NOT NULL, contextId INTEGER NOT NULL, greenContextId INTEGER, streamId INTEGER NOT NULL, correlationId INTEGER, globalPid INTEGER, demangledName INTEGER NOT NULL, shortName INTEGER NOT NULL, mangledName INTEGER, launchType INTEGER, cacheConfig INTEGER, registersPerThread INTEGER NOT NULL, gridX INTEGER NOT NULL, gridY INTEGER NOT NULL, gridZ INTEGER NOT NULL, blockX INTEGER NOT NULL, blockY INTEGER NOT NULL, blockZ INTEGER NOT NULL, staticSharedMemory INTEGER NOT NULL, dynamicSharedMemory INTEGER NOT NULL, localMemoryPerThread INTEGER NOT NULL, localMemoryTotal INTEGER NOT NULL, gridId INTEGER NOT NULL, sharedMemoryExecuted INTEGER, graphNodeId INTEGER, sharedMemoryLimitConfig INTEGER );
insert into CUPTI_ACTIVITY_KIND_KERNEL values(5463635493,5466422052,0,1,0,13,5409,0,462,463,147,1,3,32,160,1,1,1024,1,1,0,0,0,94371840,4930,0,null,0);
insert into CUPTI_ACTIVITY_KIND_KERNEL values(5466427012,5467670308,0,1,0,13,5411,0,47,48,38,1,3,32,160,1,1,1024,1,1,0,0,0,94371840,4931,0,null,0);
insert into CUPTI_ACTIVITY_KIND_KERNEL values(5467741444,5467743012,0,1,0,13,5423,0,44,45,37,1,3,16,80,1,1,1,1,1,0,0,0,94371840,4936,0,null,0);
CREATE TABLE CUPTI_ACTIVITY_KIND_MEMCPY ( start INTEGER NOT NULL, end INTEGER NOT NULL, deviceId INTEGER NOT NULL, contextId INTEGER NOT NULL, greenContextId INTEGER, streamId INTEGER NOT NULL, correlationId INTEGER, globalPid INTEGER, bytes INTEGER NOT NULL, copyKind INTEGER NOT NULL, deprecatedSrcId INTEGER, srcKind INTEGER, dstKind INTEGER, srcDeviceId INTEGER, srcContextId INTEGER, dstDeviceId INTEGER, dstContextId INTEGER, migrationCause INTEGER, graphNodeId INTEGER, virtualAddress INTEGER );
insert into CUPTI_ACTIVITY_KIND_MEMCPY values(5467677060,5467678724,0,1,0,13,5413,0,4,2,null,2,0,null,null,null,null,null,null,null);
CREATE TABLE CUPTI_ACTIVITY_KIND_MEMSET ( start INTEGER NOT NULL, end INTEGER NOT NULL, deviceId INTEGER NOT NULL, contextId INTEGER NOT NULL, greenContextId INTEGER, streamId INTEGER NOT NULL, correlationId INTEGER, globalPid INTEGER, value INTEGER NOT NULL, bytes INTEGER NOT NULL, graphNodeId INTEGER, memKind INTEGER );
insert into CUPTI_ACTIVITY_KIND_MEMSET values(5466423876,5466425188,0,1,0,13,5410,0,0,4,null,2);
insert into CUPTI_ACTIVITY_KIND_MEMSET values(5467713988,5467716100,0,1,0,13,5416,0,0,8192,null,2);
insert into CUPTI_ACTIVITY_KIND_MEMSET values(5467721860,5467723620,0,1,0,13,5418,0,0,8192,null,2);
insert into CUPTI_ACTIVITY_KIND_MEMSET values(5467730468,5467731940,0,1,0,13,5421,0,0,8192,null,2);
insert into CUPTI_ACTIVITY_KIND_MEMSET values(5467736292,5467737764,0,1,0,13,5422,0,0,8192,null,2);
CREATE TABLE StringIds (id INTEGER NOT NULL PRIMARY KEY, value TEXT NOT NULL);
insert into StringIds values(37,'_Z11read_clocksPy');
insert into StringIds values(38,'_Z9read_rowsILi0EEvPK5uint4jjPj');
insert into StringIds values(44,'read_clocks(unsigned long long *)');
insert into StringIds values(45,'read_clocks');
insert into StringIds values(47,'void read_rows<(int)0>(const uint4 *, unsigned int, unsigned int, unsigned int *)');
insert into StringIds values(48,'read_rows');
insert into StringIds values(147,'_Z9copy_rowsPK5uint4PS_j');
insert into StringIds values(462,'copy_rows(const uint4 *, uint4 *, unsigned int)');
insert into StringIds values(463,'copy_rows');
