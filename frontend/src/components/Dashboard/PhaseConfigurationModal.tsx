
import React, { useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Plus, Trash2 } from 'lucide-react';
import { toast } from '@/hooks/use-toast';
import { Phase, SubPhase } from '@/types';

interface PhaseData {
  id: string;
  name: string;
  description: string;
  startDate: string;
  endDate: string;
  subPhases: SubPhase[];
}

interface PhaseConfigurationModalProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  projectName: string;
  onConfigurationComplete: (phases: Phase[]) => void;
}

const PhaseConfigurationModal: React.FC<PhaseConfigurationModalProps> = ({
  open,
  onOpenChange,
  projectName,
  onConfigurationComplete
}) => {
  const [phases, setPhases] = useState<PhaseData[]>([
    {
      id: '1',
      name: 'Planning & Research',
      description: 'Initial planning and research phase',
      startDate: '',
      endDate: '',
      subPhases: []
    }
  ]);
  const [isLoading, setIsLoading] = useState(false);

  const addPhase = () => {
    const newPhase: PhaseData = {
      id: Date.now().toString(),
      name: '',
      description: '',
      startDate: '',
      endDate: '',
      subPhases: []
    };
    setPhases([...phases, newPhase]);
  };

  const removePhase = (phaseId: string) => {
    setPhases(phases.filter(phase => phase.id !== phaseId));
  };

  const updatePhase = (phaseId: string, updates: Partial<PhaseData>) => {
    setPhases(phases.map(phase => 
      phase.id === phaseId ? { ...phase, ...updates } : phase
    ));
  };

  const addSubPhase = (phaseId: string) => {
    const newSubPhase: SubPhase = {
      id: Date.now().toString(),
      phaseId,
      name: '',
      description: '',
      order: 0,
      status: 'pending'
    };
    
    setPhases(phases.map(phase => 
      phase.id === phaseId 
        ? { ...phase, subPhases: [...phase.subPhases, newSubPhase] }
        : phase
    ));
  };

  const removeSubPhase = (phaseId: string, subPhaseId: string) => {
    setPhases(phases.map(phase => 
      phase.id === phaseId 
        ? { ...phase, subPhases: phase.subPhases.filter(sub => sub.id !== subPhaseId) }
        : phase
    ));
  };

  const updateSubPhase = (phaseId: string, subPhaseId: string, updates: Partial<SubPhase>) => {
    setPhases(phases.map(phase => 
      phase.id === phaseId 
        ? {
            ...phase,
            subPhases: phase.subPhases.map(sub => 
              sub.id === subPhaseId ? { ...sub, ...updates } : sub
            )
          }
        : phase
    ));
  };

  const handleSave = async () => {
    // Validate phases
    const validPhases = phases.filter(phase => phase.name.trim());
    
    if (validPhases.length === 0) {
      toast({
        title: "No phases configured",
        description: "Please add at least one phase with a name.",
        variant: "destructive",
      });
      return;
    }

    setIsLoading(true);

    try {
      // Converting to proper Phase format
      const formattedPhases: Phase[] = validPhases.map((phase, index) => ({
        id: phase.id,
        projectId: '', 
        name: phase.name,
        description: phase.description,
        order: index + 1,
        status: index === 0 ? 'active' : 'pending',
        startDate: phase.startDate || undefined,
        endDate: phase.endDate || undefined,
        subPhases: phase.subPhases.map((sub, subIndex) => ({
          ...sub,
          order: subIndex + 1
        }))
      }));
      
      await new Promise(resolve => setTimeout(resolve, 1000));
      
      onConfigurationComplete(formattedPhases);
      
      toast({
        title: "Project phases configured!",
        description: `${validPhases.length} phases have been set up for ${projectName}.`,
      });

      onOpenChange(false);
    } catch (error) {
      toast({
        title: "Error saving configuration",
        description: "Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[800px] max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="text-2xl font-bold">Configure Project Phases</DialogTitle>
          <DialogDescription>
            Set up phases and sub-phases for "{projectName}". You can add timelines and break down work into manageable components.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-6">
          {phases.map((phase, phaseIndex) => (
            <Card key={phase.id} className="border-border">
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg">Phase {phaseIndex + 1}</CardTitle>
                  {phases.length > 1 && (
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => removePhase(phase.id)}
                      className="text-destructive hover:text-destructive"
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  )}
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Phase Name</Label>
                    <Input
                      placeholder="e.g., Planning & Research"
                      value={phase.name}
                      onChange={(e) => updatePhase(phase.id, { name: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Description</Label>
                    <Input
                      placeholder="Brief description of this phase"
                      value={phase.description}
                      onChange={(e) => updatePhase(phase.id, { description: e.target.value })}
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Start Date</Label>
                    <Input
                      type="date"
                      value={phase.startDate}
                      onChange={(e) => updatePhase(phase.id, { startDate: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>End Date</Label>
                    <Input
                      type="date"
                      value={phase.endDate}
                      onChange={(e) => updatePhase(phase.id, { endDate: e.target.value })}
                    />
                  </div>
                </div>

                {/* Sub-phases */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <Label className="text-sm font-medium">Sub-phases (Optional)</Label>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => addSubPhase(phase.id)}
                    >
                      <Plus className="w-3 h-3 mr-1" />
                      Add Sub-phase
                    </Button>
                  </div>

                  {phase.subPhases.map((subPhase) => (
                    <div key={subPhase.id} className="flex items-center space-x-2 p-3 bg-muted/50 rounded-lg">
                      <div className="flex-1 grid grid-cols-1 md:grid-cols-2 gap-2">
                        <Input
                          placeholder="Sub-phase name"
                          value={subPhase.name}
                          onChange={(e) => updateSubPhase(phase.id, subPhase.id, { name: e.target.value })}
                        />
                        <Input
                          placeholder="Description"
                          value={subPhase.description}
                          onChange={(e) => updateSubPhase(phase.id, subPhase.id, { description: e.target.value })}
                        />
                      </div>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => removeSubPhase(phase.id, subPhase.id)}
                        className="text-destructive hover:text-destructive"
                      >
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}

          <Button
            variant="outline"
            onClick={addPhase}
            className="w-full"
          >
            <Plus className="w-4 h-4 mr-2" />
            Add Another Phase
          </Button>

          <div className="flex space-x-3 pt-4">
            <Button
              variant="outline"
              onClick={() => onOpenChange(false)}
              className="flex-1"
            >
              Cancel
            </Button>
            <Button
              onClick={handleSave}
              disabled={isLoading}
              className="flex-1 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
            >
              {isLoading ? "Saving..." : "Save Configuration"}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default PhaseConfigurationModal;
