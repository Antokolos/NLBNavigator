
-- Isolated cancellation control, loaded before the diagnostic adapter.
do
    local wolves = v_f293bb53_86f5_4600_ac29_3b60e8da760e
    local target = v_e10b657b_d06c_4b34_be66_a7322266755c
    local attempted = false
    local autos = wolves.autos
    wolves.autos = function(...)
        if attempted then return false end
        return autos(...)
    end
    target.enter = function()
        assert(stead.here() == target)
        attempted = true
        print("P2_CANCEL entry_callback actual=page23 return=false")
        return false
    end
    local walk = nlb.nlbwalk
    nlb.nlbwalk = function(self, source, destination, technical, ...)
        if source ~= wolves or destination ~= target or technical ~= true then
            return walk(self, source, destination, technical, ...)
        end
        assert(stead.here() == wolves, "P2_CANCEL actual room before entry")
        walk(self, source, destination, technical, ...)
        assert(stead.here() == wolves and attempted, "P2_CANCEL actual room after rollback")
        print("P2_CANCEL rollback actual=WolvesDlg")
    end
end
